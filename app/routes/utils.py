from collections.abc import Sequence
from typing import Any

from fastapi import HTTPException
from sqlalchemy.orm import Query, Session

from app.models.crm import Customer, Lead


def paginate(query: Query, page: int, page_size: int) -> tuple[list[Any], int]:
    total = query.count()
    items = query.offset((page - 1) * page_size).limit(page_size).all()
    return items, total


def apply_sort(query: Query, model: Any, sort_by: str, sort_order: str, allowed: Sequence[str]) -> Query:
    if sort_by not in allowed:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid sort_by value. Allowed values: {', '.join(allowed)}",
        )

    column = getattr(model, sort_by)
    return query.order_by(column.desc() if sort_order == "desc" else column.asc())


def get_customer_or_404(db: Session, customer_id: int) -> Customer:
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise HTTPException(status_code=404, detail="Customer not found")
    return customer


def get_lead_or_404(db: Session, lead_id: int) -> Lead:
    lead = db.get(Lead, lead_id)
    if lead is None:
        raise HTTPException(status_code=404, detail="Lead not found")
    return lead


def ensure_customer_exists(db: Session, customer_id: int | None) -> None:
    if customer_id is not None:
        get_customer_or_404(db, customer_id)


def ensure_lead_exists(db: Session, lead_id: int | None) -> None:
    if lead_id is not None:
        get_lead_or_404(db, lead_id)
