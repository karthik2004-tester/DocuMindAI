# DocuMind AI

A document intelligence and decision-support app built with React, FastAPI, local Ollama models, and SQLite. AI processing stays on your computer; no external AI API key or paid AI API is required.

## Features

- Upload PDF, DOCX, and TXT files with category tagging, page-aware chunking, and local semantic embeddings.
- Ask grounded questions with citations, evidence status, action steps, and verification gaps.
- Compare two documents and save insights and activity history.

## Setup & Running Locally

### 1. Install Ollama and download the local models

Install Ollama for Windows from [ollama.com/download](https://ollama.com/download), then open PowerShell and run:

```powershell
ollama pull qwen2.5:1.5b
ollama pull nomic-embed-text
```

Keep Ollama running while using DocuMind. The chat model is deliberately small for computers with around 8 GB of memory.

### 2. Start the backend

The backend uses SQLite by default, so PostgreSQL is not required. In PowerShell:

```powershell
cd "documind_backend_connected (2)\documind_backend"
..\venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

If the backend virtual environment has not been created:

```powershell
cd "documind_backend_connected (2)\documind_backend"
py -m venv ..\venv
..\venv\Scripts\python.exe -m pip install -r requirements.txt
```

API docs: `http://127.0.0.1:8000/docs`.

Optional local settings are in `documind_backend_connected (2)\documind_backend\.env`. The Ollama defaults are `http://127.0.0.1:11434`, `qwen2.5:1.5b`, and `nomic-embed-text`.

### 3. Start the frontend

From the repository root, ensure `.env` contains `VITE_API_BASE_URL=http://127.0.0.1:8000`, then run:

```powershell
npm install
npm run dev
```

Open `http://localhost:5173`. The status banner reports whether FastAPI and both local models are ready.

## Deploy the frontend to Vercel

The React/Vite frontend can be deployed directly to Vercel:

```powershell
npx vercel
npx vercel --prod
```

Set `VITE_API_BASE_URL` in the Vercel project environment variables to the public
HTTPS URL of a separately hosted FastAPI backend. If this variable is not set,
the app uses `http://127.0.0.1:8000` only on local preview hosts.

The bundled backend is not directly deployable to Vercel as-is because it uses
local Ollama models and SQLite. Host FastAPI and persistent storage on a service
that supports Python, then enable its public HTTPS URL in CORS via
`FRONTEND_ORIGIN`.
