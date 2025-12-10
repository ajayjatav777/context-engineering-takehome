import sys
from datetime import datetime
from dnd.graph import create_game_graph, run_game_loop
from dnd.agents import SessionLogger
from dnd.state import create_initial_state


def start_game(num_turns: int = 5, custom_scenario: str = None, custom_character: dict = None) -> str:
    """
    Start a new D&D game session

    Args:
        num_turns: Number of turns to play
        custom_scenario: Optional custom starting scene
        custom_character: Optional custom character dict

    Returns:
        Session ID for later review
    """
    logger = SessionLogger()
    session_id = logger.create_session()

    # Create initial state
    initial_state = create_initial_state(
        session_id=session_id,
        scene=custom_scenario,
        character=custom_character
    )

    # Log session start
    logger.log_event(session_id, {
        "event": "session_start",
        "initial_scene": initial_state["scene_description"],
        "character": initial_state["player_character"]
    })

    # Print game header
    print(f"\n{'=' * 80}")
    print(f"🎲 D&D SESSION: {session_id}")
    print(f"{'=' * 80}\n")
    print(f"Scene: {initial_state['scene_description']}\n")

    char = initial_state["player_character"]
    print(f"Character: {char['name']} the {char['class']}")
    print(f"HP: {char['hp']}/{char['max_hp']}")
    print(f"Inventory: {', '.join(char['inventory'])}\n")

    # Create and run graph
    graph = create_game_graph()
    final_state = run_game_loop(graph, initial_state, num_turns)

    # Log session end
    logger.log_event(session_id, {
        "event": "session_end",
        "total_turns": num_turns,
        "final_character_state": final_state["player_character"]
    })

    print(f"\n{'=' * 80}")
    print(f"✅ Session complete! ID: {session_id}")
    print(f"{'=' * 80}\n")
    print(f"📖 View replay: python main.py view {session_id}")
    print(f"📚 List all sessions: python main.py list\n")

    return session_id


def view_session(session_id: str):
    """Display formatted replay of a session"""
    from utils.view_logs import format_session_replay
    format_session_replay(session_id)


def list_sessions():
    """List all available sessions"""
    logger = SessionLogger()
    sessions = logger.list_sessions()

    if not sessions:
        print("\n📚 No game sessions found.\n")
        return

    print(f"\n{'=' * 80}")
    print("📚 Available Sessions")
    print(f"{'=' * 80}\n")

    for session in sessions:
        events = logger.get_session_log(session)
        if events and events[0].get('event') == 'session_start':
            start_event = events[0]
            char = start_event.get('character', {})
            timestamp = start_event.get('timestamp', 'N/A')[:19]

            print(f"  {session}")
            print(f"    Character: {char.get('name', 'Unknown')} the {char.get('class', 'Unknown')}")
            print(f"    Started: {timestamp}")
            print()

    print(f"{'=' * 80}\n")
    print(f"View a session: python main.py view <session_id>\n")


def print_help():
    """Print usage information"""
    print("""
D&D Multi-Agent System with LangGraph
=====================================

Usage:
  python main.py play [num_turns]       Start a new game (default: 5 turns)
  python main.py view <session_id>      View a session replay
  python main.py list                   List all sessions
  python main.py help                   Show this help

Examples:
  python main.py play 10                Play a 10-turn game
  python main.py view session_20241209_143022
  python main.py list

Environment:
  Set OPENAI_API_KEY before running
    """)


def main():
    """CLI entry point"""

    if len(sys.argv) < 2:
        # Default: run a 3-turn demo
        print("🎮 Running quick 3-turn demo...")
        print("💡 Use 'python main.py help' for more options\n")
        start_game(num_turns=3)
        return

    command = sys.argv[1].lower()

    if command == "play":
        turns = int(sys.argv[2]) if len(sys.argv) > 2 else 5
        start_game(num_turns=turns)

    elif command == "view":
        if len(sys.argv) < 3:
            print("❌ Error: Please provide a session ID")
            print("Usage: python main.py view <session_id>")
            sys.exit(1)
        view_session(sys.argv[2])

    elif command == "list":
        list_sessions()

    elif command in ["help", "-h", "--help"]:
        print_help()

    else:
        print(f"❌ Unknown command: {command}")
        print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()