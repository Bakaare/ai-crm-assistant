import logging

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.crm import Note
from app.routes.utils import apply_sort, ensure_customer_exists, ensure_lead_exists, paginate
from app.schemas.common import MessageResponse, SortOrder
from app.schemas.crm import NoteCreate, NoteListResponse, NoteRead, NoteUpdate


logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/notes", tags=["Notes"])

NOTE_SORT_FIELDS = ("id", "title", "note_type", "owner", "created_at", "updated_at")


def get_note_or_404(db: Session, note_id: int) -> Note:
    note = db.get(Note, note_id)
    if note is None:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail="Note not found")
    return note


@router.post("", response_model=NoteRead, status_code=status.HTTP_201_CREATED)
def create_note(payload: NoteCreate, db: Session = Depends(get_db)) -> Note:
    ensure_customer_exists(db, payload.customer_id)
    ensure_lead_exists(db, payload.lead_id)
    note = Note(**payload.model_dump(mode="json"))
    db.add(note)
    db.commit()
    db.refresh(note)
    logger.info("Created note %s", note.id)
    return note


@router.get("", response_model=NoteListResponse)
def list_notes(
    db: Session = Depends(get_db),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    q: str | None = Query(None, min_length=1, max_length=120),
    customer_id: int | None = Query(None, ge=1),
    lead_id: int | None = Query(None, ge=1),
    note_type: str | None = Query(None, max_length=80),
    owner: str | None = Query(None, max_length=120),
    sort_by: str = Query("created_at"),
    sort_order: SortOrder = Query("desc"),
) -> NoteListResponse:
    query = db.query(Note)

    if q:
        pattern = f"%{q}%"
        query = query.filter(or_(Note.title.ilike(pattern), Note.body.ilike(pattern)))
    if customer_id:
        query = query.filter(Note.customer_id == customer_id)
    if lead_id:
        query = query.filter(Note.lead_id == lead_id)
    if note_type:
        query = query.filter(Note.note_type.ilike(f"%{note_type}%"))
    if owner:
        query = query.filter(Note.owner.ilike(f"%{owner}%"))

    query = apply_sort(query, Note, sort_by, sort_order, NOTE_SORT_FIELDS)
    items, total = paginate(query, page, page_size)
    return NoteListResponse(items=items, total=total, page=page, page_size=page_size)


@router.put("/{note_id}", response_model=NoteRead)
def update_note(note_id: int, payload: NoteUpdate, db: Session = Depends(get_db)) -> Note:
    note = get_note_or_404(db, note_id)
    values = payload.model_dump(exclude_unset=True, mode="json")
    ensure_customer_exists(db, values.get("customer_id"))
    ensure_lead_exists(db, values.get("lead_id"))
    for field, value in values.items():
        setattr(note, field, value)
    if note.customer_id is None and note.lead_id is None:
        from fastapi import HTTPException

        raise HTTPException(status_code=422, detail="A note must be linked to a customer or lead.")
    db.commit()
    db.refresh(note)
    logger.info("Updated note %s", note.id)
    return note


@router.delete("/{note_id}", response_model=MessageResponse)
def delete_note(note_id: int, db: Session = Depends(get_db)) -> MessageResponse:
    note = get_note_or_404(db, note_id)
    db.delete(note)
    db.commit()
    logger.info("Deleted note %s", note_id)
    return MessageResponse(detail="Note deleted")
