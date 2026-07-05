from __future__ import annotations

import logging
import time
from typing import Literal

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from openai import OpenAI
from pydantic import BaseModel, Field
from sqlalchemy.exc import SQLAlchemyError

from app.config import get_settings
from app.database import Base, engine
from app.models import Customer, Lead, Note
from app.routes import ai, customers, leads, notes, pipeline, search


settings = get_settings()
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(title=settings.app_name)
app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")
app.include_router(customers.router)
app.include_router(leads.router)
app.include_router(notes.router)
app.include_router(pipeline.router)
app.include_router(search.router)
app.include_router(ai.router)
Base.metadata.create_all(bind=engine)


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1200)


class ChatResponse(BaseModel):
    reply: str
    mode: Literal["ai", "demo"]


SYSTEM_PROMPT = """
You are an AI CRM Assistant for sales teams. Give concise, practical CRM advice.
Help with lead qualification, follow-up emails, pipeline hygiene, call summaries,
deal risk, prioritization, and next actions. Keep responses business-ready.
"""


@app.on_event("startup")
def startup() -> None:
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables are ready")


@app.middleware("http")
async def log_requests(request: Request, call_next):
    started = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = (time.perf_counter() - started) * 1000
    logger.info("%s %s %s %.1fms", request.method, request.url.path, response.status_code, elapsed_ms)
    return response


@app.exception_handler(SQLAlchemyError)
async def database_exception_handler(request: Request, exc: SQLAlchemyError) -> JSONResponse:
    logger.exception("Database error on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "A database error occurred."})


@app.get("/", response_class=HTMLResponse)
async def landing_page(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "app_name": settings.app_name,
        },
    )


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "app": settings.app_name}


@app.post("/api/chat", response_model=ChatResponse)
async def chat(payload: ChatRequest) -> ChatResponse:
    if settings.openai_api_key:
        try:
            client = OpenAI(api_key=settings.openai_api_key, max_retries=0, timeout=8.0)
            completion = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": payload.message},
                ],
                temperature=0.4,
                max_tokens=350,
            )
            reply = completion.choices[0].message.content or "I can help with that CRM workflow."
            return ChatResponse(reply=reply.strip(), mode="ai")
        except Exception as exc:
            logger.warning("OpenAI chat failed; returning demo fallback: %s", exc)

    reply = build_demo_reply(payload.message)
    return ChatResponse(reply=reply, mode="demo")


def build_demo_reply(message: str) -> str:
    lowered = message.lower()

    if any(word in lowered for word in ["email", "follow", "reply"]):
        return (
            "Here is a strong follow-up structure: open with the business outcome, "
            "reference the prospect's pain point, propose one next step, and make the "
            "CTA specific. Example: 'Would Tuesday at 10:00 work to map the rollout "
            "plan and confirm stakeholders?'"
        )

    if any(word in lowered for word in ["lead", "qualify", "score", "prospect"]):
        return (
            "I would qualify this lead across four signals: urgency, budget ownership, "
            "fit with your ICP, and next-step clarity. If two or more are weak, move it "
            "to nurture; if urgency and authority are strong, prioritize a discovery call."
        )

    if any(word in lowered for word in ["pipeline", "deal", "forecast", "risk"]):
        return (
            "Pipeline check: flag deals with no next meeting, no economic buyer, or no "
            "mutual close plan. For each risky opportunity, assign one next action, one "
            "owner, and one date so the forecast is based on evidence instead of hope."
        )

    return (
        "I can help turn that into a CRM action plan. Start by identifying the account, "
        "deal stage, buyer intent, and the next conversion event. Then create a short "
        "task list: update the record, draft the follow-up, schedule the next touch, "
        "and log the expected outcome."
    )
