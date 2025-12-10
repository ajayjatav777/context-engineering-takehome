"""HP Tracking Utilities - Single Source of Truth Pattern

Principles:
1. Single source of truth (memory)
2. Read early (before operations)
3. Sync often (after every operation)
4. Validate always (bounds checking)
5. Explicit updates (never rely on implicit merges)
"""
from .memory import MemoryManager


def read_hp_from_memory(memory: MemoryManager) -> int | None:
    """
    Read HP from memory (single source of truth)
    
    Args:
        memory: MemoryManager instance
    
    Returns:
        HP value from memory, or None if not found
    """
    return memory.get_fact("current_hp")


def validate_hp(hp: int, max_hp: int) -> int:
    """
    Validate HP bounds (always between 0 and max_hp)
    
    Args:
        hp: Current HP value
        max_hp: Maximum HP value
    
    Returns:
        Validated HP (clamped to 0-max_hp range)
    """
    return max(0, min(max_hp, int(hp)))


def sync_hp_to_memory(memory: MemoryManager, hp: int, max_hp: int, turn: int) -> None:
    """
    Explicitly update HP in memory (source of truth)
    
    Args:
        memory: MemoryManager instance
        hp: HP value to store
        max_hp: Maximum HP value
        turn: Current turn number
    """
    validated_hp = validate_hp(hp, max_hp)
    memory.add_fact("current_hp", validated_hp, turn)
    memory.add_fact("max_hp", max_hp, turn)


def sync_hp_to_state(state: dict, memory: MemoryManager) -> None:
    """
    Sync HP from memory to state (after every operation)
    
    Args:
        state: GameState dict to update
        memory: MemoryManager instance (source of truth)
    """
    if "player_character" not in state or not isinstance(state["player_character"], dict):
        return
    
    memory_hp = read_hp_from_memory(memory)
    if memory_hp is not None:
        max_hp = state["player_character"].get("max_hp", 20)
        validated_hp = validate_hp(memory_hp, max_hp)
        state["player_character"]["hp"] = validated_hp

