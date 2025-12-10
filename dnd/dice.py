"""Dice rolling utilities for D&D mechanics"""
import random


def roll_d20() -> int:
    """Roll a 20-sided die"""
    return random.randint(1, 20)


def roll_dice(sides: int, count: int = 1) -> int:
    """Roll dice with specified sides and count"""
    return sum(random.randint(1, sides) for _ in range(count))


def roll_with_modifier(dice_func, modifier: int = 0) -> int:
    """Roll dice and add a modifier"""
    return dice_func() + modifier


def ability_check(difficulty_class: int, modifier: int = 0) -> tuple[bool, int]:
    """
    Make an ability check against a difficulty class
    
    Returns:
        (success: bool, roll_result: int)
    """
    roll = roll_d20() + modifier
    return roll >= difficulty_class, roll

