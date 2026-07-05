from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.crm import Customer, Lead, Note
from app.schemas.crm import SearchResponse, SearchResult


router = APIRouter(prefix="/api/search", tags=["Search"])


@router.get("", response_model=SearchResponse)
def search_crm(
    q: str = Query(..., min_length=2, max_length=120),
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
) -> SearchResponse:
    pattern = f"%{q}%"

    customers = (
        db.query(Customer)
        .filter(
            or_(
                Customer.name.ilike(pattern),
                Customer.email.ilike(pattern),
                Customer.company.ilike(pattern),
                Customer.industry.ilike(pattern),
            )
        )
        .order_by(Customer.updated_at.desc())
        .limit(limit)
        .all()
    )
    leads = (
        db.query(Lead)
        .filter(
            or_(
                Lead.title.ilike(pattern),
                Lead.contact_name.ilike(pattern),
                Lead.contact_email.ilike(pattern),
                Lead.company.ilike(pattern),
                Lead.pain_points.ilike(pattern),
            )
        )
        .order_by(Lead.updated_at.desc())
        .limit(limit)
        .all()
    )
    notes = (
        db.query(Note)
        .filter(or_(Note.title.ilike(pattern), Note.body.ilike(pattern), Note.note_type.ilike(pattern)))
        .order_by(Note.updated_at.desc())
        .limit(limit)
        .all()
    )

    return SearchResponse(
        query=q,
        customers=[
            SearchResult(
                type="customer",
                id=customer.id,
                title=customer.name,
                description=customer.company or customer.email,
            )
            for customer in customers
        ],
        leads=[
            SearchResult(
                type="lead",
                id=lead.id,
                title=lead.title,
                description=f"{lead.stage} - {lead.company or lead.contact_name}",
            )
            for lead in leads
        ],
        notes=[
            SearchResult(
                type="note",
                id=note.id,
                title=note.title,
                description=note.body[:180],
            )
            for note in notes
        ],
    )
