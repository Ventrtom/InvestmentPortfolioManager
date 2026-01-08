"""
Custom SqliteSaver implementation with proper metadata serialization.

This module provides a custom SqliteSaver that handles LangChain message objects
in checkpoint metadata by using a custom JSON encoder.
"""

import json
import sqlite3
from datetime import datetime, date
from typing import Any, Dict, Optional
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.checkpoint.base import Checkpoint, CheckpointMetadata, ChannelVersions, get_checkpoint_metadata
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from langchain_core.runnables import RunnableConfig
from langchain_core.messages import BaseMessage
from loguru import logger


class MessageAwareJsonEncoder(json.JSONEncoder):
    """
    JSON encoder that handles LangChain message objects and date/datetime objects.

    This encoder serializes BaseMessage objects (HumanMessage, AIMessage, etc.)
    and datetime/date objects into JSON-serializable formats.
    """

    def default(self, obj):
        """Convert non-JSON-serializable objects to JSON-serializable format"""
        if isinstance(obj, BaseMessage):
            # Serialize message to dict format
            return {
                "__message_type__": obj.__class__.__name__,
                "content": obj.content,
                "additional_kwargs": getattr(obj, "additional_kwargs", {}),
                "type": getattr(obj, "type", "unknown"),
            }

        # Handle datetime and date objects
        if isinstance(obj, datetime):
            return obj.isoformat()

        if isinstance(obj, date):
            return obj.isoformat()

        # Let the base class handle other types
        return super().default(obj)


class CustomSqliteSaver(SqliteSaver):
    """
    SqliteSaver with custom metadata serialization.

    This class overrides the put() method to use MessageAwareJsonEncoder
    instead of standard json.dumps() for metadata, allowing LangChain message
    objects to be properly serialized.
    """

    def __init__(self, conn: sqlite3.Connection, serde: Optional[JsonPlusSerializer] = None):
        """
        Initialize custom SqliteSaver.

        Args:
            conn: SQLite database connection
            serde: Custom serializer (defaults to JsonPlusSerializer)
        """
        super().__init__(conn, serde=serde)
        logger.info("CustomSqliteSaver initialized with message-aware metadata serialization")

    def put(
        self,
        config: RunnableConfig,
        checkpoint: Checkpoint,
        metadata: CheckpointMetadata,
        new_versions: ChannelVersions,
    ) -> RunnableConfig:
        """
        Save a checkpoint to the database with custom metadata serialization.

        This method overrides SqliteSaver.put() to use MessageAwareJsonEncoder
        for metadata serialization instead of standard json.dumps().

        Args:
            config: The config to associate with the checkpoint
            checkpoint: The checkpoint to save
            metadata: Additional metadata to save with the checkpoint
            new_versions: New channel versions as of this write

        Returns:
            RunnableConfig: Updated configuration after storing the checkpoint
        """
        thread_id = config["configurable"]["thread_id"]
        checkpoint_ns = config["configurable"]["checkpoint_ns"]

        # Serialize checkpoint data using the serde (JsonPlusSerializer)
        type_, serialized_checkpoint = self.serde.dumps_typed(checkpoint)

        # Serialize metadata using MessageAwareJsonEncoder (CUSTOM OVERRIDE)
        try:
            serialized_metadata = json.dumps(
                get_checkpoint_metadata(config, metadata),
                cls=MessageAwareJsonEncoder,
                ensure_ascii=False
            ).encode("utf-8", "ignore")
        except Exception as e:
            logger.error(f"Failed to serialize metadata with MessageAwareJsonEncoder: {e}")
            # Fallback: try to serialize without problematic fields
            safe_metadata = {}
            raw_metadata = get_checkpoint_metadata(config, metadata)
            for key, value in raw_metadata.items():
                try:
                    json.dumps(value, cls=MessageAwareJsonEncoder)
                    safe_metadata[key] = value
                except:
                    logger.warning(f"Skipping non-serializable metadata field: {key}")

            serialized_metadata = json.dumps(
                safe_metadata,
                cls=MessageAwareJsonEncoder,
                ensure_ascii=False
            ).encode("utf-8", "ignore")

        # Insert checkpoint into database
        with self.cursor() as cur:
            cur.execute(
                "INSERT OR REPLACE INTO checkpoints (thread_id, checkpoint_ns, checkpoint_id, parent_checkpoint_id, type, checkpoint, metadata) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    str(config["configurable"]["thread_id"]),
                    checkpoint_ns,
                    checkpoint["id"],
                    config["configurable"].get("checkpoint_id"),
                    type_,
                    serialized_checkpoint,
                    serialized_metadata,
                ),
            )

        # Return updated config with checkpoint_id
        return {
            "configurable": {
                **config["configurable"],
                "checkpoint_id": checkpoint["id"],
            }
        }
