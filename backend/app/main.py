from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api import auth, chess, coach, learning, payments, profile, puzzles, socratic, vision, ws
from app.core.database import Base, engine, get_db
import app.models  # noqa: F401


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="CoachMate AI API",
    description="Cognitive AI Chess Tutor, Behavioral Profiler & OTB Vision Platform",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(chess.router, prefix="/api/chess", tags=["chess"])
app.include_router(profile.router, prefix="/api/profile", tags=["profile"])
app.include_router(learning.router, prefix="/api/learning", tags=["learning"])
app.include_router(puzzles.router, prefix="/api/puzzles", tags=["puzzles"])
app.include_router(coach.router, prefix="/api/coach", tags=["coach"])
app.include_router(socratic.router, prefix="/api/coach-ai", tags=["coach-ai"])
app.include_router(vision.router, prefix="/api/vision", tags=["vision"])
app.include_router(ws.router, prefix="/ws", tags=["websocket"])
app.include_router(payments.router, prefix="/api/payments", tags=["payments"])


@app.get("/health")
def health_check(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected"}
