from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from app.core.config import settings
from app.core.logger import logger
from app.core.middleware import logging_middleware
from app.database import create_tables
from app.api import auth, documents, search, chat, evaluation, health, admin


@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── Startup ──────────────────────────────────────────────
    logger.info(f"Starting {settings.APP_NAME} in {settings.ENV} mode")
    create_tables()

    logger.info("Preloading embedding model...")
    from embeddings.embedding_model import get_model
    get_model()
    logger.info("Embedding model preloaded.")

    logger.info("Preloading LLM...")
    from llm.local_llm import get_llm
    get_llm(settings.LLM_MODEL_PATH)
    logger.info("LLM preloaded.")

    yield
    # ── Shutdown (none needed currently) ────────────────────


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="""
## Enterprise AI Knowledge Platform

A production-grade AI platform with:
- 📄 **Document Intelligence** — Upload and process PDF, DOCX, TXT
- 🔍 **Semantic Search** — FAISS vector search
- 🤖 **RAG Pipeline** — Retrieval Augmented Generation
- 🧠 **Local LLM** — Mistral 7B running locally
- 👥 **Multi-Agent System** — Router, Retriever, Reasoner, Critic
- 📊 **Evaluation Framework** — Faithfulness, relevance, hallucination detection
- 🔐 **Authentication** — JWT with role-based access
    """,
    docs_url="/docs",
    redoc_url="/redoc",
    contact={
        "name": "Enterprise AI Platform",
        "email": "admin@ai-platform.com",
    },
    license_info={
        "name": "MIT",
    },
    lifespan=lifespan,
)

# ── Middleware ──────────────────────────────────────────────
app.add_middleware(BaseHTTPMiddleware, dispatch=logging_middleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ─────────────────────────────────────────────────
app.include_router(auth.router)
app.include_router(documents.router)
app.include_router(search.router)
app.include_router(chat.router)
app.include_router(evaluation.router)
app.include_router(health.router)
app.include_router(admin.router)


@app.get("/", tags=["Health"])
async def root():
    return {
        "app": settings.APP_NAME,
        "version": "1.0.0",
        "status": "running",
        "env": settings.ENV,
        "docs": "/docs",
        "health": "/health/detailed",
    }