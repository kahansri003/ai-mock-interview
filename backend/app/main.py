import random
import os
from datetime import datetime
from pathlib import Path
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func
from sqlalchemy.orm import Session

from .database import Base, engine, get_db
from .models import User, Question, InterviewSession, Answer
from . import schemas
from .auth import hash_password, verify_password, create_token, current_user
from .scoring import evaluate
from .seed import seed

Base.metadata.create_all(bind=engine)
seed()

app = FastAPI(title="AI Mock Interview API")
allowed_origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]
allowed_origins.extend(
    origin.strip()
    for origin in os.getenv("FRONTEND_URL", "").split(",")
    if origin.strip()
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(dict.fromkeys(allowed_origins)),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def answer_out(a: Answer) -> dict:
    return {
        "id": a.id, "question_id": a.question_id, "question_text": a.question.text,
        "transcript": a.transcript, "duration_sec": a.duration_sec, "word_count": a.word_count,
        "wpm": a.wpm, "filler_count": a.filler_count, "clarity": a.clarity,
        "confidence": a.confidence, "content": a.content, "overall": a.overall,
        "feedback": a.feedback, "better_answer": a.better_answer or "",
    }


def session_summary(s: InterviewSession) -> dict:
    ans = s.answers
    n = len(ans)
    avg = lambda f: round(sum(f(a) for a in ans) / n, 1) if n else 0
    return {
        "id": s.id, "role": s.role, "started_at": s.started_at.isoformat(),
        "answered": n,
        "overall": avg(lambda a: a.overall), "clarity": avg(lambda a: a.clarity),
        "confidence": avg(lambda a: a.confidence), "content": avg(lambda a: a.content),
    }


# ---------- auth ----------
@app.post("/auth/register")
def register(data: schemas.RegisterIn, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == data.email.lower()).first():
        raise HTTPException(400, "Email already registered")
    user = User(name=data.name, email=data.email.lower(), password_hash=hash_password(data.password))
    db.add(user); db.commit(); db.refresh(user)
    return {"token": create_token(user.id), "user": {"id": user.id, "name": user.name}}


@app.post("/auth/login")
def login(data: schemas.LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email.lower()).first()
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(401, "Wrong email or password")
    return {"token": create_token(user.id), "user": {"id": user.id, "name": user.name}}


@app.get("/me")
def me(user: User = Depends(current_user)):
    return {"id": user.id, "name": user.name, "email": user.email}


# ---------- interview ----------
@app.get("/roles")
def roles(db: Session = Depends(get_db)):
    rows = db.query(Question.role, func.count(Question.id)).group_by(Question.role).all()
    return [{"role": r, "questions": c} for r, c in rows]


@app.post("/sessions")
def start_session(data: schemas.SessionIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    qs = db.query(Question).filter(Question.role == data.role).all()
    if not qs:
        raise HTTPException(404, "Unknown role")
    picked = random.sample(qs, min(data.num_questions, len(qs)))
    s = InterviewSession(user_id=user.id, role=data.role)
    db.add(s); db.commit(); db.refresh(s)
    return {"session_id": s.id, "role": s.role,
            "questions": [schemas.QuestionOut.model_validate(q).model_dump() for q in picked]}


@app.post("/sessions/{session_id}/answers")
def submit_answer(session_id: int, data: schemas.AnswerIn,
                  db: Session = Depends(get_db), user: User = Depends(current_user)):
    s = db.get(InterviewSession, session_id)
    if not s or s.user_id != user.id:
        raise HTTPException(404, "Session not found")
    q = db.get(Question, data.question_id)
    if not q or q.role != s.role:
        raise HTTPException(400, "Question does not belong to this interview")
    r = evaluate(q.text, q.keywords, s.role, data.transcript, data.duration_sec)
    a = Answer(session_id=s.id, question_id=q.id, transcript=data.transcript,
               duration_sec=data.duration_sec, word_count=r["word_count"], wpm=r["wpm"],
               filler_count=r["filler_count"], clarity=r["clarity"], confidence=r["confidence"],
               content=r["content"], overall=r["overall"], feedback=r["feedback"],
               better_answer=r["better_answer"])
    db.add(a); db.commit(); db.refresh(a)
    return answer_out(a)


@app.post("/sessions/{session_id}/finish")
def finish(session_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    s = db.get(InterviewSession, session_id)
    if not s or s.user_id != user.id:
        raise HTTPException(404, "Session not found")
    s.finished_at = datetime.utcnow()
    db.commit()
    return {**session_summary(s), "answers": [answer_out(a) for a in s.answers]}


@app.get("/sessions")
def history(db: Session = Depends(get_db), user: User = Depends(current_user)):
    rows = (db.query(InterviewSession)
            .filter(InterviewSession.user_id == user.id)
            .order_by(InterviewSession.started_at.desc()).all())
    return [session_summary(s) for s in rows if s.answers]


@app.get("/sessions/{session_id}")
def session_detail(session_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    s = db.get(InterviewSession, session_id)
    if not s or s.user_id != user.id:
        raise HTTPException(404, "Session not found")
    return {**session_summary(s), "answers": [answer_out(a) for a in s.answers]}


@app.get("/stats")
def stats(db: Session = Depends(get_db), user: User = Depends(current_user)):
    """Progress over time: one point per session, oldest first."""
    rows = (db.query(InterviewSession)
            .filter(InterviewSession.user_id == user.id)
            .order_by(InterviewSession.started_at.asc()).all())
    points = [session_summary(s) for s in rows if s.answers]
    for i, p in enumerate(points, 1):
        p["label"] = f"#{i}"
    total_answers = sum(p["answered"] for p in points)
    best = max((p["overall"] for p in points), default=0)
    return {"points": points, "sessions": len(points), "answers": total_answers, "best": best}


frontend_dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if frontend_dist.is_dir():
    app.mount("/", StaticFiles(directory=str(frontend_dist), html=True), name="frontend")
else:
    @app.get("/")
    def health():
        return {"status": "AI Mock Interview API is running"}
