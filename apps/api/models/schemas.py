from typing import Any

from pydantic import BaseModel, Field

try:
    from pydantic import field_validator
except ImportError:
    from pydantic import validator

    def field_validator(field: str, *, mode: str = "before", **kwargs: Any):  # type: ignore[no-redef]
        return validator(field, pre=(mode == "before"))


# ----- Seed data -----


class SeedDataResponse(BaseModel):
    orders: list[dict[str, Any]] = Field(description="Orders from data/seed/orders.json")
    refunds: list[dict[str, Any]] = Field(description="Refunds from data/seed/refunds.json")
    inventory: list[dict[str, Any]] = Field(description="Inventory from data/seed/inventory.json")


# ----- Ingest -----


class IngestResponse(BaseModel):
    chunks_ingested: int = Field(description="Number of chunks stored in Chroma")
    fallback_used: bool = Field(default=False, description="True if OpenAI was unavailable and local embeddings were used")


# ----- Chat -----


class ChatRequest(BaseModel):
    conversation: list[dict[str, str]] = Field(
        default_factory=list,
        max_length=50,
        description="Previous messages: [{role: 'user'|'assistant', content: '...'}]",
    )
    seller_context: dict[str, Any] = Field(
        default_factory=dict,
        description="Context: orders, refunds, inventory",
    )
    user_question: str = Field(
        default="",
        min_length=0,
        max_length=4000,
        description="Current user question",
    )

    @field_validator("user_question", mode="before")
    @classmethod
    def strip_question(cls, v: Any) -> str:
        if v is None:
            return ""
        return str(v).strip()

    @field_validator("seller_context", mode="before")
    @classmethod
    def ensure_seller_context_dict(cls, v: Any) -> dict:
        if v is None:
            return {}
        if not isinstance(v, dict):
            return {}
        return v


class Citation(BaseModel):
    doc_title: str = Field(description="Source document title")
    chunk_id: str = Field(description="Chunk identifier")
    snippet: str = Field(description="Relevant text snippet")


class ChatAction(BaseModel):
    type: str = Field(
        description="One of: none, refund_response, restock_plan, customer_followup"
    )
    draft: str = Field(description="Draft text for the action")
    checklist: list[str] = Field(description="Suggested checklist items")


class ChatResponse(BaseModel):
    answer: str = Field(description="Assistant answer")
    citations: list[Citation] = Field(description="Source citations")
    action: ChatAction = Field(description="Suggested action with draft and checklist")
    meta: dict[str, Any] = Field(
        description="e.g. retrieved_chunks, confidence"
    )
