"""Memory management system for long campaigns"""
from typing import Dict, List, Any
from datetime import datetime


class MemoryManager:
    """Manages long-term memory for the game session"""
    
    def __init__(self):
        self.facts: Dict[str, Any] = {}  # Key-value store for important facts
        self.item_history: List[Dict] = []  # History of item acquisitions/uses
        self.event_timeline: List[Dict] = []  # Important events with turn numbers
        self.summaries: List[Dict] = []  # Compressed summaries of old turns
    
    def add_fact(self, key: str, value: Any, turn: int):
        """Add or update a fact in memory"""
        self.facts[key] = {
            "value": value,
            "turn": turn,
            "updated": turn
        }
    
    def get_fact(self, key: str) -> Any:
        """Retrieve a fact from memory"""
        if key in self.facts:
            return self.facts[key]["value"]
        return None
    
    def has_item(self, item_name: str) -> bool:
        """Check if player has a specific item"""
        inventory = self.get_fact("inventory") or []
        return any(item.lower() == item_name.lower() for item in inventory)
    
    def add_item(self, item_name: str, turn: int):
        """Add an item to inventory"""
        inventory = self.get_fact("inventory") or []
        if item_name not in inventory:
            inventory.append(item_name)
            self.add_fact("inventory", inventory, turn)
            self.item_history.append({
                "action": "acquired",
                "item": item_name,
                "turn": turn
            })
    
    def remove_item(self, item_name: str, turn: int):
        """Remove an item from inventory"""
        inventory = self.get_fact("inventory") or []
        if item_name in inventory:
            inventory.remove(item_name)
            self.add_fact("inventory", inventory, turn)
            self.item_history.append({
                "action": "used",
                "item": item_name,
                "turn": turn
            })
    
    def add_event(self, event_type: str, description: str, turn: int):
        """Add an important event to the timeline"""
        self.event_timeline.append({
            "type": event_type,
            "description": description,
            "turn": turn
        })
        # Keep only last 20 events
        if len(self.event_timeline) > 20:
            self.event_timeline = self.event_timeline[-20:]
    
    def get_memory_summary(self, current_turn: int) -> str:
        """Get a summary of important facts for the GM"""
        summary_parts = []
        
        # Inventory
        inventory = self.get_fact("inventory")
        if inventory:
            summary_parts.append(f"Inventory: {', '.join(inventory)}")
        
        # Lost/destroyed items (CRITICAL for preventing contradictions)
        lost_items = []
        for key, fact_data in self.facts.items():
            if key.startswith("item_lost_") and fact_data.get("value") is True:
                item_name = key.replace("item_lost_", "").replace("_", " ").title()
                lost_items.append(item_name)
        if lost_items:
            summary_parts.append(f"⚠️ LOST/DESTROYED ITEMS (not available): {', '.join(lost_items)}")
        
        # Recent important events (last 5)
        recent_events = self.event_timeline[-5:] if len(self.event_timeline) > 5 else self.event_timeline
        if recent_events:
            event_str = "; ".join([f"Turn {e['turn']}: {e['description']}" for e in recent_events])
            summary_parts.append(f"Recent Events: {event_str}")
        
        # Key facts (excluding inventory and lost items which are already listed)
        key_facts = {k: v for k, v in self.facts.items() if k != "inventory" and not k.startswith("item_lost_")}
        if key_facts:
            fact_str = "; ".join([f"{k}: {v['value']}" for k, v in key_facts.items()])
            summary_parts.append(f"Key Facts: {fact_str}")
        
        return "\n".join(summary_parts) if summary_parts else "No significant memories yet."
    
    def to_dict(self) -> Dict:
        """Convert memory to dictionary for state storage"""
        return {
            "facts": self.facts,
            "item_history": self.item_history,
            "event_timeline": self.event_timeline,
            "summaries": self.summaries
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'MemoryManager':
        """Create MemoryManager from dictionary"""
        manager = cls()
        if "facts" in data:
            manager.facts = data["facts"]
        if "item_history" in data:
            manager.item_history = data["item_history"]
        if "event_timeline" in data:
            manager.event_timeline = data["event_timeline"]
        if "summaries" in data:
            manager.summaries = data["summaries"]
        return manager

