from typing import TypedDict, Annotated, Sequence
import operator
from langchain_core.messages import BaseMessage


class GameState(TypedDict):
    """Shared state for the D&D game session"""
    messages: Annotated[Sequence[BaseMessage], operator.add]
    scene_description: str
    player_character: dict
    turn_count: int
    game_log: list
    current_action: str
    action_result: str
    session_id: str
    recent_encounters: list  # Track last few encounter types to avoid repetition
    environmental_clues: list  # Track clues mentioned but not yet explored
    memory: dict  # Memory system for long campaigns (facts, events, timeline)
    compressed_history: str  # Summarized version of old turns


def create_initial_state(session_id: str, scene: str = None, character: dict = None) -> GameState:
    """Create initial game state with defaults"""

    default_scene = """You stand at the entrance to a dark, moss-covered dungeon. 
The stone archway before you is crumbling with age, and a cold wind whispers from within. 
Your torch flickers, casting dancing shadows on the walls."""

    default_character = {
        "name": "Thorin",
        "class": "Rogue",
        "hp": 20,
        "max_hp": 20,
        "inventory": ["dagger", "lockpicks", "torch", "rope"]
    }

    # Initialize memory system (lazy import to avoid circular dependencies)
    try:
        from .memory import MemoryManager
        memory_manager = MemoryManager()
        # Initialize inventory in memory from character
        initial_inventory = (character or default_character).get("inventory", [])
        if initial_inventory:
            memory_manager.add_fact("inventory", initial_inventory.copy(), 0)
        memory_dict = memory_manager.to_dict()
    except ImportError:
        # Fallback if memory module not available
        memory_dict = {"facts": {}, "item_history": [], "event_timeline": [], "summaries": []}
    
    return {
        "messages": [],
        "scene_description": scene or default_scene,
        "player_character": character or default_character,
        "turn_count": 0,
        "game_log": [],
        "current_action": "",
        "action_result": "",
        "session_id": session_id,
        "recent_encounters": [],
        "environmental_clues": [],
        "memory": memory_dict,
        "compressed_history": ""
    }