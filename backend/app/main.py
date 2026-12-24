"""FastAPI application entry point for Sahahly AI Sales Platform MVP."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import SessionLocal, init_db
from app.routers import chat, dashboard, handoffs, knowledge, leads
from app.services.demo_seeder import seed_demo_leads
from app.services.knowledge_base import seed_knowledge_base
from app.services.scoring_engine import get_or_create_scoring_config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("sahahly.api")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    logger.info("Initializing Sahahly AI Sales Platform database...")
    init_db()
    with SessionLocal() as db:
        get_or_create_scoring_config(db)
        seed_knowledge_base(db)
        if settings.seed_demo_data:
            seed_demo_leads(db)
    logger.info("Backend ready.")
    yield


settings = get_settings()
app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="MVP backend for Sahahly AI-powered teacher lead engagement, RAG qualification, deterministic scoring, and human sales handoff.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(dashboard.router)
app.include_router(leads.router)
app.include_router(chat.router)
app.include_router(handoffs.router)
app.include_router(knowledge.router)
