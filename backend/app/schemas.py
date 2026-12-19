from typing import List, Optional
from pydantic import BaseModel, EmailStr, Field


class RegisterIn(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=6, max_length=100)


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class SessionIn(BaseModel):
    role: str
    num_questions: int = Field(default=5, ge=1, le=10)


class AnswerIn(BaseModel):
    question_id: int
    transcript: str = Field(min_length=1, max_length=5000)
    duration_sec: float = Field(ge=0, le=900)


class QuestionOut(BaseModel):
    id: int
    text: str
    difficulty: str

    class Config:
        from_attributes = True


class AnswerOut(BaseModel):
    id: int
    question_id: int
    question_text: str
    transcript: str
    duration_sec: float
    word_count: int
    wpm: float
    filler_count: int
    clarity: float
    confidence: float
    content: float
    overall: float
    feedback: str
    better_answer: Optional[str] = ""
