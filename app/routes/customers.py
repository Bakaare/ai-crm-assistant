import logging

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.crm import Customer, CustomerStatus
from app.routes.utils import apply_sort, get_customer_or_404, paginate
from app.schemas.common import MessageResponse, SortOrder
from app.schemas.crm import CustomerCreate, CustomerListResponse, CustomerRead, CustomerUpdate


logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/customers", tags=["Customers"])

CUSTOMER_SORT_FIELDS = ("id", "name", "company", "industry", "status", "owner", "created_at", "updated_at")


@router.post("", response_model=CustomerRead, status_code=status.HTTP_201_CREATED)
def create_customer(payload: CustomerCreate, db: Session = Depends(get_db)) -> Customer:
    customer = Customer(**payload.model_dump(mode="json"))
    db.add(customer)
    db.commit()
    db.refresh(customer)
    logger.info("Created customer %s", customer.id)
    return customer


@router.get("", response_model=CustomerListResponse)
def list_customers(
    db: Session = Depends(get_db),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    q: str | None = Query(None, min_length=1, max_length=120),
    status_filter: CustomerStatus | None = Query(None, alias="status"),
    industry: str | None = Query(None, max_length=120),
    owner: str | None = Query(None, max_length=120),
    sort_by: str = Query("created_at"),
    sort_order: SortOrder = Query("desc"),
) -> CustomerListResponse:
    query = db.query(Customer)

    if q:
        pattern = f"%{q}%"
        query = query.filter(
            or_(
                Customer.name.ilike(pattern),
                Customer.email.ilike(pattern),
                Customer.company.ilike(pattern),
            )
        )
    if status_filter:
        query = query.filter(Customer.status == status_filter.value)
    if industry:
        query = query.filter(Customer.industry.ilike(f"%{industry}%"))
    if owner:
        query = query.filter(Customer.owner.ilike(f"%{owner}%"))

    query = apply_sort(query, Customer, sort_by, sort_order, CUSTOMER_SORT_FIELDS)
    items, total = paginate(query, page, page_size)
    return CustomerListResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/{customer_id}", response_model=CustomerRead)
def get_customer(customer_id: int, db: Session = Depends(get_db)) -> Customer:
    return get_customer_or_404(db, customer_id)


@router.put("/{customer_id}", response_model=CustomerRead)
def update_customer(customer_id: int, payload: CustomerUpdate, db: Session = Depends(get_db)) -> Customer:
    customer = get_customer_or_404(db, customer_id)
    for field, value in payload.model_dump(exclude_unset=True, mode="json").items():
        setattr(customer, field, value)
    db.commit()
    db.refresh(customer)
    logger.info("Updated customer %s", customer.id)
    return customer


@router.delete("/{customer_id}", response_model=MessageResponse)
def delete_customer(customer_id: int, db: Session = Depends(get_db)) -> MessageResponse:
    customer = get_customer_or_404(db, customer_id)
    db.delete(customer)
    db.commit()
    logger.info("Deleted customer %s", customer_id)
    return MessageResponse(detail="Customer deleted")
