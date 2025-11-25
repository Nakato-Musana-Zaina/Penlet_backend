# app/crud/quiz.py

from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from typing import Optional, List
from datetime import datetime
import random

from app.models.quizzes.quiz import (
    Quiz, Question, QuizAttempt, Answer,
    DifficultyLevel, AttemptStatus
)
from app.schemas.quizzes.quiz import (
    QuizCreate, QuizUpdate, QuestionCreate,
    AnswerSubmit
)


# Quiz CRUD
def get_quiz(db: Session, quiz_id: int) -> Optional[Quiz]:
    """Get quiz by ID."""
    return db.query(Quiz).filter(Quiz.id == quiz_id).first()


def get_quizzes(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    subject: Optional[str] = None,
    curriculum: Optional[str] = None,
    difficulty: Optional[DifficultyLevel] = None,
    is_published: Optional[bool] = None,
    is_practice: Optional[bool] = None,
    owner_id: Optional[int] = None
) -> List[Quiz]:
    """Get quizzes with filters."""
    query = db.query(Quiz)
    
    if subject:
        query = query.filter(Quiz.subject == subject)
    if curriculum:
        query = query.filter(Quiz.curriculum == curriculum)
    if difficulty:
        query = query.filter(Quiz.difficulty == difficulty)
    if is_published is not None:
        query = query.filter(Quiz.is_published == is_published)
    if is_practice is not None:
        query = query.filter(Quiz.is_practice == is_practice)
    if owner_id:
        query = query.filter(Quiz.owner_id == owner_id)
    
    return query.order_by(desc(Quiz.created_at)).offset(skip).limit(limit).all()


def create_quiz(db: Session, quiz: QuizCreate, owner_id: int) -> Quiz:
    """Create new quiz with questions."""
    db_quiz = Quiz(
        **quiz.dict(exclude={'questions'}),
        owner_id=owner_id
    )
    db.add(db_quiz)
    db.flush()
    
    # Add questions
    for question_data in quiz.questions:
        db_question = Question(
            **question_data.dict(),
            quiz_id=db_quiz.id
        )
        db.add(db_question)
    
    db.commit()
    db.refresh(db_quiz)
    return db_quiz


def update_quiz(db: Session, quiz_id: int, quiz_update: QuizUpdate) -> Optional[Quiz]:
    """Update quiz."""
    db_quiz = get_quiz(db, quiz_id)
    if not db_quiz:
        return None
    
    update_data = quiz_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_quiz, field, value)
    
    db.commit()
    db.refresh(db_quiz)
    return db_quiz


def delete_quiz(db: Session, quiz_id: int) -> bool:
    """Delete quiz and all related data."""
    db_quiz = get_quiz(db, quiz_id)
    if not db_quiz:
        return False
    
    db.delete(db_quiz)
    db.commit()
    return True


# Question CRUD
def add_question_to_quiz(db: Session, quiz_id: int, question: QuestionCreate) -> Question:
    """Add question to quiz."""
    db_question = Question(
        **question.dict(),
        quiz_id=quiz_id
    )
    db.add(db_question)
    db.commit()
    db.refresh(db_question)
    return db_question


def get_question(db: Session, question_id: int) -> Optional[Question]:
    """Get question by ID."""
    return db.query(Question).filter(Question.id == question_id).first()


# Quiz Attempt CRUD
def create_attempt(db: Session, quiz_id: int, user_id: int) -> QuizAttempt:
    """Create new quiz attempt."""
    quiz = get_quiz(db, quiz_id)
    max_score = sum(q.points for q in quiz.questions)
    
    db_attempt = QuizAttempt(
        quiz_id=quiz_id,
        user_id=user_id,
        max_score=max_score
    )
    db.add(db_attempt)
    db.commit()
    db.refresh(db_attempt)
    return db_attempt


def get_attempt(db: Session, attempt_id: int) -> Optional[QuizAttempt]:
    """Get quiz attempt by ID."""
    return db.query(QuizAttempt).filter(QuizAttempt.id == attempt_id).first()


def get_user_attempts(
    db: Session,
    user_id: int,
    skip: int = 0,
    limit: int = 100,
    subject: Optional[str] = None
) -> List[QuizAttempt]:
    """Get user's quiz attempts."""
    query = db.query(QuizAttempt).filter(QuizAttempt.user_id == user_id)
    
    if subject:
        query = query.join(Quiz).filter(Quiz.subject == subject)
    
    return query.order_by(desc(QuizAttempt.started_at)).offset(skip).limit(limit).all()


def submit_answer(db: Session, attempt_id: int, answer_data: AnswerSubmit) -> Answer:
    """Submit answer to question."""
    question = get_question(db, answer_data.question_id)
    
    # Check if answer already exists
    existing_answer = db.query(Answer).filter(
        Answer.attempt_id == attempt_id,
        Answer.question_id == answer_data.question_id
    ).first()
    
    # Check if answer is correct
    is_correct = answer_data.answer_text.strip().lower() == question.correct_answer.strip().lower()
    points_earned = question.points if is_correct else 0.0
    
    if existing_answer:
        # Update existing answer
        existing_answer.answer_text = answer_data.answer_text
        existing_answer.is_correct = is_correct
        existing_answer.points_earned = points_earned
        db.commit()
        db.refresh(existing_answer)
        return existing_answer
    else:
        # Create new answer
        db_answer = Answer(
            attempt_id=attempt_id,
            question_id=answer_data.question_id,
            answer_text=answer_data.answer_text,
            is_correct=is_correct,
            points_earned=points_earned
        )
        db.add(db_answer)
        db.commit()
        db.refresh(db_answer)
        return db_answer


def complete_attempt(db: Session, attempt_id: int) -> QuizAttempt:
    """Complete quiz attempt and calculate score."""
    attempt = get_attempt(db, attempt_id)
    
    # Calculate score
    total_score = sum(answer.points_earned for answer in attempt.answers)
    percentage = (total_score / attempt.max_score * 100) if attempt.max_score > 0 else 0
    
    # Calculate time taken
    time_taken = int((datetime.utcnow() - attempt.started_at).total_seconds())
    
    # Update attempt
    attempt.score = total_score
    attempt.percentage = percentage
    attempt.status = AttemptStatus.COMPLETED
    attempt.completed_at = datetime.utcnow()
    attempt.time_taken = time_taken
    
    db.commit()
    db.refresh(attempt)
    return attempt


# Statistics and Leaderboard
def get_quiz_statistics(db: Session, quiz_id: int) -> dict:
    """Get quiz statistics."""
    attempts = db.query(QuizAttempt).filter(QuizAttempt.quiz_id == quiz_id).all()
    completed = [a for a in attempts if a.status == AttemptStatus.COMPLETED]
    
    if not completed:
        return {
            "total_attempts": len(attempts),
            "completed_attempts": 0,
            "average_score": 0.0,
            "average_time_taken": 0,
            "pass_rate": 0.0
        }
    
    quiz = get_quiz(db, quiz_id)
    passed = [a for a in completed if a.percentage >= quiz.passing_score]
    
    return {
        "total_attempts": len(attempts),
        "completed_attempts": len(completed),
        "average_score": sum(a.score for a in completed) / len(completed),
        "average_time_taken": sum(a.time_taken for a in completed) // len(completed),
        "pass_rate": len(passed) / len(completed) * 100 if completed else 0.0
    }


def get_quiz_leaderboard(db: Session, quiz_id: int, limit: int = 10) -> List[dict]:
    """Get quiz leaderboard."""
    attempts = (
        db.query(QuizAttempt)
        .filter(
            QuizAttempt.quiz_id == quiz_id,
            QuizAttempt.status == AttemptStatus.COMPLETED
        )
        .order_by(desc(QuizAttempt.percentage), QuizAttempt.time_taken)
        .limit(limit)
        .all()
    )
    
    return attempts


def get_practice_questions(
    db: Session,
    subject: Optional[str] = None,
    difficulty: Optional[DifficultyLevel] = None,
    limit: int = 10
) -> List[Question]:
    """Get random practice questions."""
    query = db.query(Question).join(Quiz).filter(Quiz.is_practice == True)
    
    if subject:
        query = query.filter(Quiz.subject == subject)
    if difficulty:
        query = query.filter(Quiz.difficulty == difficulty)
    
    questions = query.all()
    return random.sample(questions, min(limit, len(questions)))


def count_user_attempts(db: Session, user_id: int, quiz_id: int) -> int:
    """Count user's attempts for a specific quiz."""
    return db.query(QuizAttempt).filter(
        QuizAttempt.user_id == user_id,
        QuizAttempt.quiz_id == quiz_id
    ).count()
