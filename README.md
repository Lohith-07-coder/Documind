# DocuMind

AI Knowledge Assistant built using React and FastAPI.

## Current Phase

Phase 1 — Project Foundation

## Architecture

```text
React + Vite
      ↓
REST API
      ↓
FastAPI
```

## Running Backend

```bash
cd backend
python -m venv venv
```

Activate the environment (Windows):
```cmd
venv\Scripts\activate
```
or (Linux/macOS):
```bash
source venv/bin/activate
```

Install requirements:
```bash
pip install -r requirements.txt
```

Run dev server:
```bash
uvicorn app.main:app --reload
```

Backend will be available at: `http://localhost:8000`
API Docs available at: `http://localhost:8000/docs` and `http://localhost:8000/redoc`

## Running Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend will be available at: `http://localhost:5173`

## Current Functionality

* React frontend
* FastAPI backend
* REST communication
* Health check endpoint (`GET /api/health`)
* Environment configuration (`.env`)
* CORS configuration
* Basic Docker foundation

## Future Phases

```text
Phase 2 → PDF Processing
Phase 3 → Chunking + Metadata
Phase 4 → Embeddings + Vector Search
Phase 5 → Basic RAG
Phase 6 → Hybrid Retrieval
Phase 7 → Re-ranking
Phase 8 → Evaluation
Phase 9 → Multi-document Reasoning
Phase 10 → Production Deployment
```
