# DocuMind AI

A document intelligence and decision-support app built with React and FastAPI.
Local development uses Ollama and SQLite; the Vercel deployment uses hosted
PostgreSQL/pgvector, Supabase Auth, and a hosted OpenAI-compatible model API.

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

Open `http://localhost:5173`. The status banner reports whether FastAPI and the local models are ready.

## Deploy frontend and backend to Vercel

Vercel Services deploy the Vite frontend and FastAPI backend together. Supabase
provides persistent PostgreSQL/pgvector storage and sign-in; a hosted
OpenAI-compatible endpoint provides chat and embeddings. Ollama remains
available for local development.

### 1. Create Supabase resources

1. Create a Supabase project and enable the `vector` database extension.
2. Create one Auth user for the private workspace. Disable public sign-ups.
3. Copy the project's URL, publishable/anon key, PostgreSQL connection string,
   and that user's UUID. Use the session-pooler connection string for Vercel.

### 2. Configure Vercel environment variables

Add these variables to the Vercel project for every environment you will use.
Do not commit secret values:

| Variable | Value |
| --- | --- |
| `DATABASE_URL` | Supabase PostgreSQL session-pooler URL |
| `SUPABASE_URL` | Supabase project URL |
| `SUPABASE_ANON_KEY` | Supabase publishable/anon key |
| `DOCUMIND_ALLOWED_USER_ID` | UUID of the single authorized Supabase user |
| `VITE_SUPABASE_URL` | Same Supabase project URL |
| `VITE_SUPABASE_ANON_KEY` | Same publishable/anon key |
| `AI_PROVIDER` | `openai_compatible` |
| `OPENAI_BASE_URL` | `https://api.openai.com/v1` (or your compatible endpoint) |
| `OPENAI_API_KEY` | Secret key for that endpoint |
| `OPENAI_CHAT_MODEL` | `gpt-4o-mini` or a compatible JSON-output chat model |
| `OPENAI_EMBEDDING_MODEL` | `text-embedding-3-small` (768 dimensions) |
| `MAX_UPLOAD_MB` | `4` |

`DOCUMIND_ALLOWED_USER_ID` makes the API reject every other Supabase account.
The Vercel backend fails closed if its database or authentication settings are
missing. Keep secret variables server-side; only the Supabase publishable key
uses the `VITE_` prefix.

### 3. Deploy

Connect this GitHub repository to Vercel or run:

```powershell
npx vercel --prod
```

The Vercel Services routing sends `/api/*` and `/health` to FastAPI and other
paths to the frontend. The frontend calls the API on the same origin, so
`VITE_API_BASE_URL` is only needed for local development. Vercel's request
payload limit means uploads are capped at 4 MB in this configuration.

### Local development

Copy the root `.env.example` to `.env` and set the Vite Supabase variables only
if you want to test hosted sign-in locally. Without them, the Vite development
server keeps the existing local, unauthenticated workflow. The backend uses
SQLite and local Ollama by default.
