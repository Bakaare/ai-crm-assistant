from pydantic import BaseModel, Field


class AIContextRequest(BaseModel):
    customer_id: int | None = Field(default=None, ge=1)
    lead_id: int | None = Field(default=None, ge=1)
    notes: str | None = Field(default=None, max_length=8000)
    objective: str | None = Field(default=None, max_length=1000)


class SalesEmailRequest(AIContextRequest):
    tone: str = Field(default="professional", min_length=2, max_length=80)
    call_to_action: str | None = Field(default=None, max_length=255)


class ConversationSummaryRequest(BaseModel):
    transcript: str = Field(..., min_length=10, max_length=16000)


class AIResponse(BaseModel):
    result: str
    mode: str
