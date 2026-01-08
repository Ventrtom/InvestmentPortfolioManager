"""
Conversation Memory - Manages conversation context and memory persistence.
Wraps LangGraph's MemorySaver for conversation memory.
"""

from typing import Dict, Any, Optional, List
from datetime import datetime
from langgraph.checkpoint.memory import MemorySaver
from loguru import logger

from config.settings import settings


class ConversationMemory:
    """
    Manages conversation memory using LangGraph's MemorySaver.

    Provides utilities for:
    - Creating conversation threads
    - Loading conversation history
    - Managing conversation context

    Note: MemorySaver stores conversations in memory (not persisted).
    """

    def __init__(self, db_path: Optional[str] = None):
        """
        Initialize conversation memory.

        Args:
            db_path: Path to SQLite database (optional, not used with MemorySaver)
        """
        self.db_path = db_path or settings.DATABASE_PATH
        self.checkpointer = MemorySaver()
        logger.info("Conversation memory initialized (in-memory)")

    def create_thread_id(self, user_id: str = "default") -> str:
        """
        Create a new conversation thread ID.

        Args:
            user_id: User identifier (default: "default")

        Returns:
            Thread ID string (format: user_id_timestamp)
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        thread_id = f"{user_id}_{timestamp}"
        logger.info(f"Created thread ID: {thread_id}")
        return thread_id

    def get_config(self, thread_id: str) -> Dict[str, Any]:
        """
        Get LangGraph config for a conversation thread.

        Args:
            thread_id: Conversation thread ID

        Returns:
            Config dictionary for LangGraph invoke
        """
        return {
            "configurable": {
                "thread_id": thread_id
            }
        }

    def get_checkpointer(self) -> MemorySaver:
        """
        Get the MemorySaver checkpointer instance.

        Returns:
            MemorySaver instance
        """
        return self.checkpointer

    def get_conversation_history(self, thread_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        """
        Retrieve conversation history for a thread.

        Args:
            thread_id: Conversation thread ID
            limit: Maximum number of messages to retrieve

        Returns:
            List of message dictionaries

        Note: This is a placeholder. LangGraph's SqliteSaver doesn't expose
        a direct history API, but checkpoints are stored internally.
        """
        logger.info(f"Retrieving conversation history for thread {thread_id} (limit={limit})")

        # In a production system, you would query the checkpoints table directly
        # For now, we return an empty list as checkpoints are managed internally by LangGraph

        logger.warning("Direct conversation history retrieval not implemented (checkpoints managed by LangGraph)")
        return []

    def clear_thread(self, thread_id: str) -> bool:
        """
        Clear conversation history for a specific thread.

        Args:
            thread_id: Thread ID to clear

        Returns:
            True if successful, False otherwise

        Note: This is a placeholder. Direct deletion would require
        manual SQL queries to the checkpoints table.
        """
        logger.warning(f"Thread clearing not implemented: {thread_id}")
        logger.info("To clear conversation history, manually delete from checkpoints table")
        return False

    def list_threads(self) -> List[str]:
        """
        List all conversation threads.

        Returns:
            List of thread IDs

        Note: Requires direct database query. Not implemented in this version.
        """
        logger.warning("Thread listing not implemented")
        return []


# Singleton instance
_memory_instance: Optional[ConversationMemory] = None


def get_memory() -> ConversationMemory:
    """
    Get singleton ConversationMemory instance.

    Returns:
        ConversationMemory instance
    """
    global _memory_instance

    if _memory_instance is None:
        _memory_instance = ConversationMemory()

    return _memory_instance


__all__ = ['ConversationMemory', 'get_memory']
