# Enterprise AI Knowledge Platform

Production-grade AI platform with RAG, Multi-Agent reasoning, and Evaluation Framework.

## Stack
- **Backend**: FastAPI + PostgreSQL + Redis
- **AI**: Sentence Transformers + FAISS + Local LLM (Mistral)
- **Frontend**: Streamlit
- **Infrastructure**: Docker

## Run
```bash
docker compose up --build
```

## Endpoints
- API: http://localhost:8000
- Docs: http://localhost:8000/docs
- Frontend: http://localhost:8501