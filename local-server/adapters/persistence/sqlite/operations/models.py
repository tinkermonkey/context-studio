"""
SQLAlchemy ORM models for operations.db.
"""

from typing import Any

from adapters.persistence.sqlite.naming import NAMING_CONVENTION
from sqlalchemy import (
    MetaData,
    JSON,
    Boolean,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class OperationsBase(DeclarativeBase):
    """Declarative base of the operations.db models."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class PipelineConfiguration(OperationsBase):
    """
    User-created pipeline configuration record.

    System configs are code-defined and live in the in-memory registry.
    User-created configs are persisted here and loaded into the registry at startup.
    """

    __tablename__ = "pipeline_configurations"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    config_ref: Mapped[str] = mapped_column(String, nullable=False, index=True)
    pipeline_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    implementation_id: Mapped[str] = mapped_column(String, nullable=False)
    name: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    provider: Mapped[str] = mapped_column(String, nullable=False)
    model: Mapped[str] = mapped_column(String, nullable=False)
    # Stage key -> {"system"?, "user"?}: only the prompts that differ from the
    # implementation's defaults (see domain/pipelines/stage_prompts.py)
    stage_prompts: Mapped[dict | None] = mapped_column(JSON)
    # Unset (NULL) means the implementation's default configuration's value
    # (domain/pipelines/selection.py), never a default of this table's own
    temperature: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    top_p: Mapped[float] = mapped_column(Float, nullable=False, default=0.9)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    deleted_at: Mapped[str | None] = mapped_column(String)
    created_at: Mapped[str] = mapped_column(String, nullable=False)
    updated_at: Mapped[str] = mapped_column(String, nullable=False)


class ChatConversation(OperationsBase):
    """A conversation with the chat assistant."""

    __tablename__ = "chat_conversations"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    title: Mapped[str] = mapped_column(String, nullable=False)
    model: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[str] = mapped_column(String, nullable=False)
    updated_at: Mapped[str] = mapped_column(String, nullable=False, index=True)


class ChatMessageRecord(OperationsBase):
    """
    One message in a chat conversation.

    `blocks` holds the message content as a JSON list of typed blocks (text,
    context, tool_use, tool_result, reasoning); `page_context` the page the user
    was viewing, for user messages.
    """

    __tablename__ = "chat_messages"
    __table_args__ = (UniqueConstraint("conversation_id", "seq", name="uk_chat_message_seq"),)

    id: Mapped[str] = mapped_column(String, primary_key=True)
    conversation_id: Mapped[str] = mapped_column(
        String,
        ForeignKey("chat_conversations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    seq: Mapped[int] = mapped_column(Integer, nullable=False)
    role: Mapped[str] = mapped_column(String, nullable=False)
    blocks: Mapped[list] = mapped_column(JSON, nullable=False)
    page_context: Mapped[dict | None] = mapped_column(JSON)
    tokens_in: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    tokens_out: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[str] = mapped_column(String, nullable=False)
