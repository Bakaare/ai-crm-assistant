import logging

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.crm import Lead, LeadStage, LeadStatus
from app.routes.utils import apply_sort, ensure_customer_exists, get_lead_or_404, paginate
from app.schemas.common import MessageResponse, SortOrder
from app.schemas.crm import LeadCreate, LeadListResponse, LeadRead, LeadUpdate


logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/leads", tags=["Leads"])

LEAD_SORT_FIELDS = (
    "id",
    "title",
    "contact_name",
    "company",
    "stage",
    "status",
    "value",
    "probability",
    "owner",
    "created_at",
    "updated_at",
)


@router.post("", response_model=LeadRead, status_code=status.HTTP_201_CREATED)
def create_lead(payload: LeadCreate, db: Session = Depends(get_db)) -> Lead:
    ensure_customer_exists(db, payload.customer_id)
    lead = Lead(**payload.model_dump(mode="json"))
    db.add(lead)
    db.commit()
    db.refresh(lead)
    logger.info("Created lead %s", lead.id)
    return lead


@router.get("", response_model=LeadListResponse)
def list_leads(
    db: Session = Depends(get_db),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    q: str | None = Query(None, min_length=1, max_length=120),
    customer_id: int | None = Query(None, ge=1),
    stage: LeadStage | None = None,
    status_filter: LeadStatus | None = Query(None, alias="status"),
    owner: str | None = Query(None, max_length=120),
    min_value: float | None = Query(None, ge=0),
    max_value: float | None = Query(None, ge=0),
    sort_by: str = Query("created_at"),
    sort_order: SortOrder = Query("desc"),
) -> LeadListResponse:
    query = db.query(Lead)

    if q:
        pattern = f"%{q}%"
        query = query.filter(
            or_(
                Lead.title.ilike(pattern),
                Lead.contact_name.ilike(pattern),
                Lead.contact_email.ilike(pattern),
                Lead.company.ilike(pattern),
            )
        )
    if customer_id:
        query = query.filter(Lead.customer_id == customer_id)
    if stage:
        query = query.filter(Lead.stage == stage.value)
    if status_filter:
        query = query.filter(Lead.status == status_filter.value)
    if owner:
        query = query.filter(Lead.owner.ilike(f"%{owner}%"))
    if min_value is not None:
        query = query.filter(Lead.value >= min_value)
    if max_value is not None:
        query = query.filter(Lead.value <= max_value)

    query = apply_sort(query, Lead, sort_by, sort_order, LEAD_SORT_FIELDS)
    items, total = paginate(query, page, page_size)
    return LeadListResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/{lead_id}", response_model=LeadRead)
def get_lead(lead_id: int, db: Session = Depends(get_db)) -> Lead:
    return get_lead_or_404(db, lead_id)


@router.put("/{lead_id}", response_model=LeadRead)
def update_lead(lead_id: int, payload: LeadUpdate, db: Session = Depends(get_db)) -> Lead:
    lead = get_lead_or_404(db, lead_id)
    values = payload.model_dump(exclude_unset=True, mode="json")
    ensure_customer_exists(db, values.get("customer_id"))
    for field, value in values.items():
        setattr(lead, field, value)
    db.commit()
    db.refresh(lead)
    logger.info("Updated lead %s", lead.id)
    return lead


@router.delete("/{lead_id}", response_model=MessageResponse)
def delete_lead(lead_id: int, db: Session = Depends(get_db)) -> MessageResponse:
    lead = get_lead_or_404(db, lead_id)
    db.delete(lead)
    db.commit()
    logger.info("Deleted lead %s", lead_id)
    return MessageResponse(detail="Lead deleted")
