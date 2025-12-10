"""Context windowing and message summarization for long campaigns"""
from typing import List
from langchain_core.messages import BaseMessage


class ContextManager:
    """Manages context window by compressing old messages"""
    
    MAX_RECENT_MESSAGES = 10  # Keep last N messages in full detail
    COMPRESSION_THRESHOLD = 20  # Start compressing when we have this many messages
    
    @staticmethod
    def compress_messages(messages: List[BaseMessage], current_turn: int) -> tuple[List[BaseMessage], str]:
        """
        Compress old messages, keeping recent ones in full detail.
        
        Returns:
            (compressed_messages, summary_text)
        """
        if len(messages) <= ContextManager.COMPRESSION_THRESHOLD:
            return messages, ""
        
        # Keep recent messages in full
        recent_messages = messages[-ContextManager.MAX_RECENT_MESSAGES:]
        old_messages = messages[:-ContextManager.MAX_RECENT_MESSAGES]
        
        # Create summary of old messages
        summary_parts = []
        for i, msg in enumerate(old_messages):
            if hasattr(msg, 'content'):
                content = msg.content[:100]  # First 100 chars
                role = getattr(msg, 'name', 'Unknown')
                summary_parts.append(f"Turn {i//2 + 1}: {role}: {content}...")
        
        summary = f"Previous turns summary ({len(old_messages)} messages):\n" + "\n".join(summary_parts[:10])  # Limit summary size
        
        # Return compressed version: summary + recent messages
        return recent_messages, summary
    
    @staticmethod
    def get_context_window(messages: List[BaseMessage], compressed_history: str = "") -> List[BaseMessage]:
        """
        Get the context window to use, with compression if needed.
        """
        if len(messages) <= ContextManager.COMPRESSION_THRESHOLD:
            return messages
        
        compressed, new_summary = ContextManager.compress_messages(messages, 0)
        return compressed

