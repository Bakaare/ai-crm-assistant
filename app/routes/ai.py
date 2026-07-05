from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.ai import AIContextRequest, AIResponse, ConversationSummaryRequest, SalesEmailRequest
from app.services.ai import build_record_context, generate_ai_response


router = APIRouter(prefix="/api/ai", tags=["AI CRM"])


@router.post("/customer-summary", response_model=AIResponse)
def customer_summary(payload: AIContextRequest, db: Session = Depends(get_db)) -> AIResponse:
    context = build_record_context(db, payload.customer_id, payload.lead_id)
    prompt = f"Create a CRM customer summary with risks, opportunities, and next steps.\n{context}\nNotes: {payload.notes}"
    fallback = (
        "Customer summary: focus on account fit, open opportunities, recent engagement, "
        "risk signals, and one clear next step for the owner."
    )
    result, mode = generate_ai_response(prompt, fallback)
    return AIResponse(result=result, mode=mode)


@router.post("/follow-up-suggestions", response_model=AIResponse)
def follow_up_suggestions(payload: AIContextRequest, db: Session = Depends(get_db)) -> AIResponse:
    context = build_record_context(db, payload.customer_id, payload.lead_id)
    prompt = f"Suggest practical follow-up actions for this CRM context.\n{context}\nObjective: {payload.objective}"
    fallback = (
        "Recommended follow-up: send a concise recap, confirm the business pain, ask for the "
        "next stakeholder meeting, and create a CRM task with a due date within two business days."
    )
    result, mode = generate_ai_response(prompt, fallback)
    return AIResponse(result=result, mode=mode)


@router.post("/sales-email", response_model=AIResponse)
def sales_email(payload: SalesEmailRequest, db: Session = Depends(get_db)) -> AIResponse:
    context = build_record_context(db, payload.customer_id, payload.lead_id)
    prompt = (
        f"Write a {payload.tone} sales email using the CRM context. "
        f"CTA: {payload.call_to_action}. Objective: {payload.objective}.\n{context}\nNotes: {payload.notes}"
    )
    fallback = (
        "Subject: Next step on your CRM priorities\n\nHi there,\n\nThanks for the conversation. "
        "Based on your priorities, the next useful step is to confirm the business outcome, "
        "align stakeholders, and map the rollout plan.\n\nWould you be open to a short call this week?"
    )
    result, mode = generate_ai_response(prompt, fallback)
    return AIResponse(result=result, mode=mode)


@router.post("/meeting-preparation", response_model=AIResponse)
def meeting_preparation(payload: AIContextRequest, db: Session = Depends(get_db)) -> AIResponse:
    context = build_record_context(db, payload.customer_id, payload.lead_id)
    prompt = f"Prepare a sales meeting brief with agenda, discovery questions, risks, and desired outcome.\n{context}"
    fallback = (
        "Meeting prep: confirm the buyer's top priority, validate decision criteria, identify missing "
        "stakeholders, review timeline, and close with one mutually agreed next action."
    )
    result, mode = generate_ai_response(prompt, fallback)
    return AIResponse(result=result, mode=mode)


@router.post("/next-best-action", response_model=AIResponse)
def next_best_action(payload: AIContextRequest, db: Session = Depends(get_db)) -> AIResponse:
    context = build_record_context(db, payload.customer_id, payload.lead_id)
    prompt = f"Recommend the single next best CRM action and explain why.\n{context}\nObjective: {payload.objective}"
    fallback = (
        "Next best action: book a stakeholder-alignment call and send a recap beforehand. "
        "This creates evidence for the pipeline and turns interest into a measurable next step."
    )
    result, mode = generate_ai_response(prompt, fallback)
    return AIResponse(result=result, mode=mode)


@router.post("/conversation-notes-summary", response_model=AIResponse)
def conversation_notes_summary(payload: ConversationSummaryRequest) -> AIResponse:
    prompt = (
        "Summarize this sales conversation into CRM-ready notes with pain points, stakeholders, "
        f"objections, next steps, and follow-up tasks.\nTranscript:\n{payload.transcript}"
    )
    fallback = (
        "CRM summary: capture the buyer pain, decision process, current objections, agreed next step, "
        "owner, due date, and any open questions that could create deal risk."
    )
    result, mode = generate_ai_response(prompt, fallback)
    return AIResponse(result=result, mode=mode)
