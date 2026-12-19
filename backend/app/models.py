from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from .database import Base


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class Question(Base):
    __tablename__ = "questions"
    id = Column(Integer, primary_key=True)
    role = Column(String(60), nullable=False, index=True)
    text = Column(Text, nullable=False)
    difficulty = Column(String(20), default="easy")
    keywords = Column(String(255), default="")  # comma separated, used by the fallback scorer


class InterviewSession(Base):
    __tablename__ = "interview_sessions"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    role = Column(String(60), nullable=False)
    started_at = Column(DateTime, default=datetime.utcnow)
    finished_at = Column(DateTime, nullable=True)
    answers = relationship("Answer", back_populates="session", cascade="all, delete-orphan")


class Answer(Base):
    __tablename__ = "answers"
    id = Column(Integer, primary_key=True)
    session_id = Column(Integer, ForeignKey("interview_sessions.id"), nullable=False, index=True)
    question_id = Column(Integer, ForeignKey("questions.id"), nullable=False)
    transcript = Column(Text, nullable=False)
    duration_sec = Column(Float, default=0)
    word_count = Column(Integer, default=0)
    wpm = Column(Float, default=0)
    filler_count = Column(Integer, default=0)
    clarity = Column(Float, default=0)
    confidence = Column(Float, default=0)
    content = Column(Float, default=0)
    overall = Column(Float, default=0)
    feedback = Column(Text, default="")
    better_answer = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)

    session = relationship("InterviewSession", back_populates="answers")
    question = relationship("Question")
