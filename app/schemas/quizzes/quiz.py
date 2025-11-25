# app/schemas/quiz.py

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


class DifficultyLevel(str, Enum):
    easy = "easy"
    medium = "medium"
    hard = "hard"


class QuestionType(str, Enum):
    multiple_choice = "multiple_choice"
    true_false = "true_false"
    short_answer = "short_answer"
    essay = "essay"
    fill_blank = "fill_blank"


class AttemptStatus(str, Enum):
    in_progress = "in_progress"
    completed = "completed"
    abandoned = "abandoned"


# Question Schemas
class QuestionBase(BaseModel):
    question_text: str
    question_type: QuestionType
    points: float = 1.0
    order: int = 0
    explanation: Optional[str] = None
    options: Optional[Dict[str, str]] = None  # For multiple choice
    correct_answer: str


class QuestionCreate(QuestionBase):
    pass


class QuestionUpdate(BaseModel):
    question_text: Optional[str] = None
    question_type: Optional[QuestionType] = None
    points: Optional[float] = None
    order: Optional[int] = None
    explanation: Optional[str] = None
    options: Optional[Dict[str, str]] = None
    correct_answer: Optional[str] = None


class Question(QuestionBase):
    id: int
    quiz_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class QuestionPublic(BaseModel):
    """Question without correct answer for active quizzes"""
    id: int
    question_text: str
    question_type: QuestionType
    points: float
    order: int
    options: Optional[Dict[str, str]] = None

    class Config:
        from_attributes = True


# Quiz Schemas
class QuizBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    subject: Optional[str] = None
    curriculum: Optional[str] = None
    difficulty: DifficultyLevel = DifficultyLevel.medium
    time_limit: Optional[int] = None
    passing_score: float = 60.0
    is_published: bool = False
    is_practice: bool = False
    max_attempts: int = 0
    shuffle_questions: bool = False
    show_correct_answers: bool = True


class QuizCreate(QuizBase):
    questions: List[QuestionCreate] = []


class QuizUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    subject: Optional[str] = None
    curriculum: Optional[str] = None
    difficulty: Optional[DifficultyLevel] = None
    time_limit: Optional[int] = None
    passing_score: Optional[float] = None
    is_published: Optional[bool] = None
    is_practice: Optional[bool] = None
    max_attempts: Optional[int] = None
    shuffle_questions: Optional[bool] = None
    show_correct_answers: Optional[bool] = None


class Quiz(QuizBase):
    id: int
    owner_id: int
    created_at: datetime
    updated_at: datetime
    questions: List[Question] = []

    class Config:
        from_attributes = True


class QuizPublic(QuizBase):
    """Quiz with questions without answers for students"""
    id: int
    owner_id: int
    created_at: datetime
    questions: List[QuestionPublic] = []

    class Config:
        from_attributes = True


class QuizList(BaseModel):
    """Simplified quiz for list views"""
    id: int
    title: str
    description: Optional[str]
    subject: Optional[str]
    curriculum: Optional[str]
    difficulty: DifficultyLevel
    time_limit: Optional[int]
    is_published: bool
    is_practice: bool
    question_count: int
    owner_id: int
    created_at: datetime

    class Config:
        from_attributes = True


# Answer Schemas
class AnswerSubmit(BaseModel):
    question_id: int
    answer_text: str


class Answer(BaseModel):
    id: int
    attempt_id: int
    question_id: int
    answer_text: str
    is_correct: bool
    points_earned: float
    created_at: datetime

    class Config:
        from_attributes = True


class AnswerDetail(Answer):
    """Answer with question details for results"""
    question: QuestionPublic
    correct_answer: Optional[str] = None
    explanation: Optional[str] = None


# Quiz Attempt Schemas
class QuizAttemptStart(BaseModel):
    quiz_id: int


class QuizAttempt(BaseModel):
    id: int
    quiz_id: int
    user_id: int
    status: AttemptStatus
    score: float
    max_score: float
    percentage: float
    started_at: datetime
    completed_at: Optional[datetime]
    time_taken: int

    class Config:
        from_attributes = True


class QuizAttemptDetail(QuizAttempt):
    quiz: QuizPublic
    answers: List[Answer] = []


class QuizResult(BaseModel):
    attempt: QuizAttempt
    quiz: Quiz
    answers: List[AnswerDetail]
    passed: bool
    total_questions: int
    correct_answers: int


# Statistics & Leaderboard Schemas
class QuizStatistics(BaseModel):
    quiz_id: int
    quiz_title: str
    total_attempts: int
    completed_attempts: int
    average_score: float
    average_time_taken: int
    pass_rate: float
    question_statistics: List[Dict[str, Any]]


class LeaderboardEntry(BaseModel):
    user_id: int
    username: str
    score: float
    percentage: float
    time_taken: int
    completed_at: datetime
    rank: int

    class Config:
        from_attributes = True


class PracticeQuestion(BaseModel):
    question: QuestionPublic
    subject: str
    difficulty: DifficultyLevel