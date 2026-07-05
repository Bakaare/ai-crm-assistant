from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from app.models.crm import CustomerStatus, LeadStage, LeadStatus
from app.schemas.common import PageMeta


class CustomerBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=160)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=40)
    company: str | None = Field(default=None, max_length=160)
    industry: str | None = Field(default=None, max_length=120)
    status: CustomerStatus = CustomerStatus.prospect
    annual_revenue: float | None = Field(default=None, ge=0)
    owner: str | None = Field(default=None, max_length=120)

    @field_validator("phone", "company", "industry", "owner")
    @classmethod
    def empty_string_to_none(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            return None
        return value.strip() if isinstance(value, str) else value


class CustomerCreate(CustomerBase):
    pass


class CustomerUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=40)
    company: str | None = Field(default=None, max_length=160)
    industry: str | None = Field(default=None, max_length=120)
    status: CustomerStatus | None = None
    annual_revenue: float | None = Field(default=None, ge=0)
    owner: str | None = Field(default=None, max_length=120)


class CustomerRead(CustomerBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CustomerListResponse(PageMeta):
    items: list[CustomerRead]


class LeadBase(BaseModel):
    customer_id: int | None = Field(default=None, ge=1)
    title: str = Field(..., min_length=2, max_length=180)
    contact_name: str = Field(..., min_length=2, max_length=160)
    contact_email: EmailStr | None = None
    company: str | None = Field(default=None, max_length=160)
    source: str | None = Field(default=None, max_length=120)
    stage: LeadStage = LeadStage.new
    status: LeadStatus = LeadStatus.open
    value: float | None = Field(default=None, ge=0)
    probability: float = Field(default=0.1, ge=0, le=1)
    owner: str | None = Field(default=None, max_length=120)
    expected_close_date: str | None = Field(default=None, max_length=20)
    pain_points: str | None = Field(default=None, max_length=2000)
    next_step: str | None = Field(default=None, max_length=255)


class LeadCreate(LeadBase):
    pass


class LeadUpdate(BaseModel):
    customer_id: int | None = Field(default=None, ge=1)
    title: str | None = Field(default=None, min_length=2, max_length=180)
    contact_name: str | None = Field(default=None, min_length=2, max_length=160)
    contact_email: EmailStr | None = None
    company: str | None = Field(default=None, max_length=160)
    source: str | None = Field(default=None, max_length=120)
    stage: LeadStage | None = None
    status: LeadStatus | None = None
    value: float | None = Field(default=None, ge=0)
    probability: float | None = Field(default=None, ge=0, le=1)
    owner: str | None = Field(default=None, max_length=120)
    expected_close_date: str | None = Field(default=None, max_length=20)
    pain_points: str | None = Field(default=None, max_length=2000)
    next_step: str | None = Field(default=None, max_length=255)


class LeadRead(LeadBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class LeadListResponse(PageMeta):
    items: list[LeadRead]


class NoteBase(BaseModel):
    customer_id: int | None = Field(default=None, ge=1)
    lead_id: int | None = Field(default=None, ge=1)
    title: str = Field(..., min_length=2, max_length=180)
    body: str = Field(..., min_length=2, max_length=8000)
    note_type: str = Field(default="general", min_length=2, max_length=80)
    owner: str | None = Field(default=None, max_length=120)

    @model_validator(mode="after")
    def require_parent(self) -> "NoteBase":
        if self.customer_id is None and self.lead_id is None:
            raise ValueError("A note must be linked to a customer or lead.")
        return self


class NoteCreate(NoteBase):
    pass


class NoteUpdate(BaseModel):
    customer_id: int | None = Field(default=None, ge=1)
    lead_id: int | None = Field(default=None, ge=1)
    title: str | None = Field(default=None, min_length=2, max_length=180)
    body: str | None = Field(default=None, min_length=2, max_length=8000)
    note_type: str | None = Field(default=None, min_length=2, max_length=80)
    owner: str | None = Field(default=None, max_length=120)


class NoteRead(NoteBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class NoteListResponse(PageMeta):
    items: list[NoteRead]


class PipelineMoveRequest(BaseModel):
    stage: LeadStage
    next_step: str | None = Field(default=None, max_length=255)
    probability: float | None = Field(default=None, ge=0, le=1)


class PipelineStageSummary(BaseModel):
    stage: LeadStage
    count: int
    total_value: float
    weighted_value: float


class PipelineSummaryResponse(BaseModel):
    total_leads: int
    total_value: float
    weighted_value: float
    stages: list[PipelineStageSummary]


class SearchResult(BaseModel):
    type: str
    id: int
    title: str
    description: str | None = None


class SearchResponse(BaseModel):
    query: str
    customers: list[SearchResult]
    leads: list[SearchResult]
    notes: list[SearchResult]
