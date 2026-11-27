# DocuMind AI connected backend

This backend connects the React frontend to FastAPI and local Ollama models.
It supports PDF, DOCX, and TXT ingestion; embeddings; RAG question answering;
document comparison; saved insights; activity history; and overview statistics.

## Important
- Local development starter, not production-ready.
- No authentication or per-user access isolation yet. Do not expose publicly or use for sensitive/private documents until this is added.
- Original file bytes are not persisted; extracted text/chunks are stored.
- Scanned PDFs need OCR.
- Ollama runs AI models locally; no external AI API key is needed.
- SQLite is the default database. PostgreSQL + pgvector remains optional.

## Local AI models
Install Ollama, then download the configured chat and embedding models:
```powershell
ollama pull qwen2.5:1.5b
ollama pull nomic-embed-text
```
Keep Ollama running at `http://127.0.0.1:11434`.

## Windows PowerShell setup
Copy `.env.example` to `.env` if you need to change the defaults. SQLite and the
Ollama URL/model defaults work without any secrets or external API keys.
Then run:
```powershell
py -m venv ..\venv
..\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
If activation is blocked:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
..\venv\Scripts\Activate.ps1
```
API docs: http://127.0.0.1:8000/docs

## Frontend
Copy `frontend-integration/api.js` to your React project at `src/services/api.js`.
Copy `frontend-integration/.env.example` to the frontend `.env`.
The frontend must call these functions instead of the existing hardcoded demo answer.

## Endpoints
- GET /health
- GET /api/overview
- GET /api/documents
- POST /api/documents (multipart field `file`)
- DELETE /api/documents/{document_id}
- POST /api/ask (JSON: {"question":"What are the eligibility rules?","top_k":5})
- POST /api/compare (JSON: {"document_ids":[1,2],"question":"Compare requirements"})
- GET /api/insights
- POST /api/insights
- DELETE /api/insights/{insight_id}
- GET /api/activity

Test in Swagger at http://127.0.0.1:8000/docs after starting Ollama and the backend.
