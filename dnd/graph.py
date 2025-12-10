from langgraph.graph import StateGraph

from .state import GameState
from .agents import GMAgent, PlayerAgent
from .memory import MemoryManager
from .hp_tracker import sync_hp_to_state, sync_hp_to_memory, read_hp_from_memory, validate_hp


def create_game_graph() -> StateGraph:
    """
    Build the LangGraph workflow for D&D game

    Flow: Player → GM → Player → GM → ...

    Returns:
        Compiled StateGraph ready for execution
    """

    # Initialize agents
    player_agent = PlayerAgent()
    gm_agent = GMAgent()

    # Create the graph
    workflow = StateGraph(GameState)

    # Add agent nodes
    workflow.add_node("player", player_agent)
    workflow.add_node("gm", gm_agent)

    # Define edges - alternating turns
    workflow.add_edge("player", "gm")
    workflow.add_edge("gm", "player")

    # Set entry point
    workflow.set_entry_point("player")

    return workflow.compile()


def run_game_loop(graph, initial_state: GameState, num_turns: int = 5) -> GameState:
    """
    Execute the game loop for a specified number of turns

    Args:
        graph: Compiled LangGraph
        initial_state: Starting game state
        num_turns: Number of player-GM cycles to run

    Returns:
        Final game state
    """
    state = initial_state
    turn = 0
    done = False

    # Use stream to manually control execution and stop after num_turns cycles
    # Each cycle = player → gm (2 nodes)
    max_nodes = num_turns * 2
    
    for chunk in graph.stream(state, {"recursion_limit": max_nodes + 10}):
        if done:
            break
            
        for node_name, node_state in chunk.items():
            # PRINCIPLE: Read early (before operations)
            # Read memory from node_state (latest state from LangGraph)
            memory = MemoryManager.from_dict(node_state.get('memory', {}))
            
            # PRINCIPLE: Sync often (after every operation)
            # Sync HP from memory (source of truth) to state
            # CRITICAL: Do this BEFORE updating state reference so next node gets synced HP
            sync_hp_to_state(node_state, memory)
            
            # CRITICAL: Also update memory dict in node_state to ensure it's passed to next node
            node_state["memory"] = memory.to_dict()
            
            # Update our local state reference (LangGraph already merged everything)
            state = node_state
            
            # After each GM node completes, that's the end of a cycle
            if node_name == "gm":
                # Ensure memory reflects the latest HP from this GM outcome (authoritative)
                if "player_character" in state:
                    pc_hp = state["player_character"].get("hp")
                    pc_max = state["player_character"].get("max_hp", 20)
                    if pc_hp is not None:
                        sync_hp_to_memory(memory, pc_hp, pc_max, state.get("turn_count", 0))
                        state["memory"] = memory.to_dict()
                        # Re-sync state from memory for consistency
                        sync_hp_to_state(state, memory)
                
                turn += 1
                
                # PRINCIPLE: Read early (before display)
                # Get HP from memory (source of truth)
                memory = MemoryManager.from_dict(state.get('memory', {}))
                
                # PRINCIPLE: Sync often (before display)
                # Ensure state HP is synced from memory
                sync_hp_to_state(state, memory)
                
                # Read HP for display
                memory_hp = read_hp_from_memory(memory)
                char = state.get('player_character', {})
                max_hp = char.get('max_hp', 20)
                
                if memory_hp is not None:
                    display_hp = validate_hp(memory_hp, max_hp)
                else:
                    # Fallback: use state HP and store in memory
                    display_hp = char.get('hp', max_hp)
                    if isinstance(display_hp, (int, float)) and display_hp != '?':
                        display_hp = validate_hp(int(display_hp), max_hp)
                        sync_hp_to_memory(memory, display_hp, max_hp, turn)
                        state["memory"] = memory.to_dict()
                        state["player_character"]["hp"] = display_hp

                # Print turn summary - show both Player action and GM outcome
                print(f"\n{'─' * 80}")
                print(f"Turn {turn}")
                print(f"{'─' * 80}")
                print(f"HP: {display_hp}/{max_hp}\n")
                
                # Get player action from state (most reliable source)
                player_action = state.get('current_action', '')
                if not player_action:
                    # Fallback: try to extract from messages
                    messages = state.get('messages', [])
                    for msg in reversed(messages):
                        if hasattr(msg, 'name') and msg.name and msg.name != 'GameMaster':
                            player_action = msg.content
                            break
                        elif isinstance(msg.content, str) and msg.content.startswith('Player:'):
                            player_action = msg.content.replace('Player: ', '').strip()
                            break
                
                if player_action:
                    print("⚔️  PLAYER ACTION:")
                    print(f"   {player_action}\n")
                
                # Get GM outcome from state (most reliable source)
                gm_outcome = state.get('action_result', '')
                if not gm_outcome:
                    # Fallback: try to extract from messages
                    messages = state.get('messages', [])
                    for msg in reversed(messages):
                        if hasattr(msg, 'name') and msg.name == 'GameMaster':
                            gm_outcome = msg.content
                            break
                        elif isinstance(msg.content, str) and msg.content.startswith('GM:'):
                            gm_outcome = msg.content.replace('GM: ', '').strip()
                            break
                
                if gm_outcome:
                    print("🎲 GM OUTCOME:")
                    print(f"   {gm_outcome}\n")
                
                # Special handling for Turn 50 (or final turn) - generate summary
                if turn == num_turns or turn == 50:
                    memory = MemoryManager.from_dict(state.get('memory', {}))
                    summary = memory.get_memory_summary(turn)
                    print(f"\n{'═' * 80}")
                    print(f"📖 ADVENTURE SUMMARY (Turn {turn})")
                    print(f"{'═' * 80}")
                    print(f"\n{summary}")
                    print(f"\n{'═' * 80}\n")
                
                # Check if we should stop AFTER processing this turn
                if turn >= num_turns:
                    done = True
                    break  # Break out of inner loop after completing this turn

    # Properly merge nested structures like player_character
    final_state = {**initial_state, **state}
    # Deep merge player_character if it exists in both
    if "player_character" in state and "player_character" in initial_state:
        final_state["player_character"] = {**initial_state["player_character"], **state["player_character"]}
    return final_state