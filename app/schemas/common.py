from typing import Literal

from pydantic import BaseModel, Field


SortOrder = Literal["asc", "desc"]


class PageMeta(BaseModel):
    total: int = Field(..., ge=0)
    page: int = Field(..., ge=1)
    page_size: int = Field(..., ge=1, le=100)


class MessageResponse(BaseModel):
    detail: str
