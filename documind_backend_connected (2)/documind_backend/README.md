# DocuMind AI connected backend

This backend connects the React frontend to FastAPI and local Ollama or a hosted
OpenAI-compatible model endpoint.
It supports PDF, DOCX, and TXT ingestion; embeddings; RAG question answering;
document comparison; saved insights; activity history; and overview statistics.

## Important
- Vercel production deployments require Supabase authentication, an allowlisted
  user UUID, a persistent PostgreSQL database, and a configured AI provider.
- Vercel deployments allow one authorized account; public sign-ups are not
  supported.
- Original file bytes are not persisted; extracted text/chunks are stored.
- Scanned PDFs need OCR.
- Local development uses Ollama without an external AI API key. Vercel uses a
  hosted OpenAI-compatible endpoint.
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
The repository root frontend already uses the authenticated API client at
`src/services/api.js` and Supabase client at `src/services/supabase.js`. The
`frontend-integration` folder contains the original unauthenticated API sample
for local integrations only; add a Supabase bearer token before using it with a
production backend.

## Vercel deployment

The repository root `vercel.json` configures separate Vite and FastAPI services.
See the root README for Supabase setup and the complete Vercel environment
variable list. Never set `DATABASE_URL` to SQLite on Vercel.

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
