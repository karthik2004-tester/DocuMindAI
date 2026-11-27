from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.auth import require_authenticated_user
from app.config import FRONTEND_ORIGIN
from app.database import initialize_database
from app.routers import documents, chat, insights, dashboard
from app.services.ai_service import get_ai_status


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database()
    yield


app = FastAPI(
    title="DocuMind AI API",
    version="1.1.0",
    description="Document intelligence, structured decision support, comparison, insights and activity.",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_ORIGIN, "http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(documents.router)
app.include_router(chat.router)
app.include_router(insights.router)
app.include_router(dashboard.router)


@app.get("/")
def root():
    return {"message": "DocuMind AI backend is running.", **get_ai_status()}


@app.get("/health")
def health():
    return {"status": "healthy", **get_ai_status()}


@app.get("/api/auth/me")
def current_user(user: dict = Depends(require_authenticated_user)):
    return {"id": user["id"], "email": user.get("email")}
