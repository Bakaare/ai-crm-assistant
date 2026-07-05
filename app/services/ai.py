import logging

from fastapi import HTTPException
from openai import OpenAI
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.crm import Customer, Lead, Note


logger = logging.getLogger(__name__)
settings = get_settings()

CRM_SYSTEM_PROMPT = (
    "You are an expert AI CRM assistant for B2B sales teams. Be concise, practical, "
    "and specific. Focus on buyer context, pipeline quality, next actions, and revenue outcomes."
)


def generate_ai_response(prompt: str, fallback: str) -> tuple[str, str]:
    if not settings.openai_api_key:
        return fallback, "demo"

    try:
        client = OpenAI(api_key=settings.openai_api_key, max_retries=0, timeout=8.0)
        completion = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": CRM_SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            temperature=0.35,
            max_tokens=520,
        )
    except Exception as exc:
        logger.warning("OpenAI CRM endpoint failed; returning demo fallback: %s", exc)
        return fallback, "demo"

    return (completion.choices[0].message.content or fallback).strip(), "ai"


def build_record_context(db: Session, customer_id: int | None, lead_id: int | None) -> str:
    parts: list[str] = []

    if customer_id:
        customer = db.get(Customer, customer_id)
        if customer is None:
            raise HTTPException(status_code=404, detail="Customer not found")
        parts.append(
            "Customer: "
            f"{customer.name}; company={customer.company}; industry={customer.industry}; "
            f"status={customer.status}; owner={customer.owner}; revenue={customer.annual_revenue}"
        )

    if lead_id:
        lead = db.get(Lead, lead_id)
        if lead is None:
            raise HTTPException(status_code=404, detail="Lead not found")
        parts.append(
            "Lead: "
            f"{lead.title}; contact={lead.contact_name}; company={lead.company}; stage={lead.stage}; "
            f"status={lead.status}; value={lead.value}; probability={lead.probability}; "
            f"pain_points={lead.pain_points}; next_step={lead.next_step}"
        )

        recent_notes = (
            db.query(Note)
            .filter(Note.lead_id == lead_id)
            .order_by(Note.created_at.desc())
            .limit(5)
            .all()
        )
        if recent_notes:
            parts.append("Recent lead notes: " + " | ".join(f"{note.title}: {note.body}" for note in recent_notes))

    if customer_id and not lead_id:
        recent_notes = (
            db.query(Note)
            .filter(Note.customer_id == customer_id)
            .order_by(Note.created_at.desc())
            .limit(5)
            .all()
        )
        if recent_notes:
            parts.append("Recent customer notes: " + " | ".join(f"{note.title}: {note.body}" for note in recent_notes))

    return "\n".join(parts) if parts else "No CRM record context was provided."
