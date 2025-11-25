# app/api/v1/endpoints/quizzes.py

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional

from app.db.session import get_db
from app.schemas.quizzes.quiz import (
    Quiz, QuizCreate, QuizUpdate, QuizList, QuizPublic,
    QuizAttempt, QuizAttemptStart, AnswerSubmit, Answer,
    QuizResult, QuizStatistics, LeaderboardEntry,
    PracticeQuestion, DifficultyLevel, Question
)
from app.services.quiz_service import QuizService
from app.api.v1.endpoints.auth import get_current_user
from app.crud import quiz as quiz_crud
from app.models.auth.user import UserRole

router = APIRouter(prefix="/quizzes", tags=["quizzes"])
quiz_service = QuizService()


@router.get("/", response_model=List[QuizList])
def list_quizzes(
    skip: int = 0,
    limit: int = 100,
    subject: Optional[str] = None,
    curriculum: Optional[str] = None,
    difficulty: Optional[DifficultyLevel] = None,
    is_practice: Optional[bool] = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """List all available quizzes with filtering."""
    # Students only see published quizzes
    is_published = None if current_user["role"] in [UserRole.TEACHER.value, UserRole.ADMIN.value] else True
    
    quizzes = quiz_crud.get_quizzes(
        db,
        skip=skip,
        limit=limit,
        subject=subject,
        curriculum=curriculum,
        difficulty=difficulty,
        is_published=is_published,
        is_practice=is_practice
    )
    
    # Add question count
    quiz_list = []
    for quiz in quizzes:
        quiz_dict = {
            "id": quiz.id,
            "title": quiz.title,
            "description": quiz.description,
            "subject": quiz.subject,
            "curriculum": quiz.curriculum,
            "difficulty": quiz.difficulty,
            "time_limit": quiz.time_limit,
            "is_published": quiz.is_published,
            "is_practice": quiz.is_practice,
            "question_count": len(quiz.questions),
            "owner_id": quiz.owner_id,
            "created_at": quiz.created_at
        }
        quiz_list.append(QuizList(**quiz_dict))
    
    return quiz_list


@router.post("/", response_model=Quiz, status_code=status.HTTP_201_CREATED)
def create_quiz(
    quiz: QuizCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Create a new quiz (teacher/admin only)."""
    return quiz_service.create_quiz(
        db,
        quiz,
        current_user["id"],
        current_user["role"]
    )


@router.get("/{quiz_id}", response_model=QuizPublic)
def get_quiz(
    quiz_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get specific quiz details."""
    quiz = quiz_service.get_quiz(
        db,
        quiz_id,
        current_user["id"],
        current_user["role"]
    )
    
    # Return quiz without correct answers for students
    if current_user["role"] == UserRole.STUDENT.value:
        return quiz
    
    return quiz


@router.put("/{quiz_id}", response_model=Quiz)
def update_quiz(
    quiz_id: int,
    quiz_update: QuizUpdate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Update quiz (teacher/admin only)."""
    return quiz_service.update_quiz(
        db,
        quiz_id,
        quiz_update,
        current_user["id"],
        current_user["role"]
    )


@router.delete("/{quiz_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_quiz(
    quiz_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Delete quiz."""
    quiz_service.delete_quiz(
        db,
        quiz_id,
        current_user["id"],
        current_user["role"]
    )
    return None


@router.post("/{quiz_id}/start", response_model=QuizAttempt)
def start_quiz(
    quiz_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Start a quiz attempt."""
    return quiz_service.start_quiz(db, quiz_id, current_user["id"])


@router.post("/attempts/{attempt_id}/answer", response_model=Answer)
def submit_answer(
    attempt_id: int,
    answer: AnswerSubmit,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Submit answer to quiz question."""
    return quiz_service.submit_answer(
        db,
        attempt_id,
        answer,
        current_user["id"]
    )


@router.post("/attempts/{attempt_id}/submit", response_model=QuizAttempt)
def complete_quiz(
    attempt_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Submit completed quiz."""
    return quiz_service.complete_quiz(db, attempt_id, current_user["id"])


@router.get("/attempts/{attempt_id}/results", response_model=QuizResult)
def get_quiz_results(
    attempt_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get quiz results."""
    return quiz_service.get_quiz_results(
        db,
        attempt_id,
        current_user["id"],
        current_user["role"]
    )


@router.get("/attempts/", response_model=List[QuizAttempt])
def get_user_attempts(
    skip: int = 0,
    limit: int = 100,
    subject: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get user's quiz attempts history."""
    return quiz_crud.get_user_attempts(
        db,
        current_user["id"],
        skip=skip,
        limit=limit,
        subject=subject
    )


@router.get("/{quiz_id}/leaderboard", response_model=List[LeaderboardEntry])
def get_quiz_leaderboard(
    quiz_id: int,
    limit: int = 10,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get quiz leaderboard."""
    attempts = quiz_crud.get_quiz_leaderboard(db, quiz_id, limit)
    
    leaderboard = []
    for rank, attempt in enumerate(attempts, start=1):
        entry = LeaderboardEntry(
            user_id=attempt.user_id,
            username=attempt.user.username,
            score=attempt.score,
            percentage=attempt.percentage,
            time_taken=attempt.time_taken,
            completed_at=attempt.completed_at,
            rank=rank
        )
        leaderboard.append(entry)
    
    return leaderboard


@router.get("/practice/", response_model=List[PracticeQuestion])
def get_practice_questions(
    subject: Optional[str] = None,
    difficulty: Optional[DifficultyLevel] = None,
    limit: int = 10,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get practice questions."""
    questions = quiz_crud.get_practice_questions(
        db,
        subject=subject,
        difficulty=difficulty,
        limit=limit
    )
    
    practice_questions = []
    for question in questions:
        pq = PracticeQuestion(
            question=question,
            subject=question.quiz.subject,
            difficulty=question.quiz.difficulty
        )
        practice_questions.append(pq)
    
    return practice_questions


@router.get("/{quiz_id}/statistics", response_model=QuizStatistics)
def get_quiz_statistics(
    quiz_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get quiz statistics (teacher/admin)."""
    return quiz_service.get_quiz_statistics(
        db,
        quiz_id,
        current_user["id"],
        current_user["role"]
    )
