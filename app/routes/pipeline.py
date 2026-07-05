import logging

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.crm import Lead, LeadStage
from app.routes.utils import get_lead_or_404
from app.schemas.crm import LeadRead, PipelineMoveRequest, PipelineStageSummary, PipelineSummaryResponse


logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/pipeline", tags=["Pipeline"])


@router.post("/leads/{lead_id}/move", response_model=LeadRead)
def move_lead_stage(lead_id: int, payload: PipelineMoveRequest, db: Session = Depends(get_db)) -> Lead:
    lead = get_lead_or_404(db, lead_id)
    lead.stage = payload.stage.value
    if payload.next_step is not None:
        lead.next_step = payload.next_step
    if payload.probability is not None:
        lead.probability = payload.probability
    db.commit()
    db.refresh(lead)
    logger.info("Moved lead %s to stage %s", lead.id, lead.stage)
    return lead


@router.get("/summary", response_model=PipelineSummaryResponse)
def pipeline_summary(db: Session = Depends(get_db)) -> PipelineSummaryResponse:
    rows = (
        db.query(
            Lead.stage,
            func.count(Lead.id),
            func.coalesce(func.sum(Lead.value), 0.0),
            func.coalesce(func.sum(Lead.value * Lead.probability), 0.0),
        )
        .group_by(Lead.stage)
        .all()
    )

    by_stage = {
        stage: {
            "count": count,
            "total_value": float(total_value or 0),
            "weighted_value": float(weighted_value or 0),
        }
        for stage, count, total_value, weighted_value in rows
    }

    summaries = [
        PipelineStageSummary(
            stage=stage,
            count=by_stage.get(stage.value, {}).get("count", 0),
            total_value=by_stage.get(stage.value, {}).get("total_value", 0.0),
            weighted_value=by_stage.get(stage.value, {}).get("weighted_value", 0.0),
        )
        for stage in LeadStage
    ]

    return PipelineSummaryResponse(
        total_leads=sum(item.count for item in summaries),
        total_value=sum(item.total_value for item in summaries),
        weighted_value=sum(item.weighted_value for item in summaries),
        stages=summaries,
    )
