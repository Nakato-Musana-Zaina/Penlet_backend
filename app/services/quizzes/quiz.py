# app/services/quiz_service.py

from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from typing import List, Optional

from app.models.quizzes.quiz import Quiz, QuizAttempt, AttemptStatus
from app.models.auth.user import UserRole
from app.schemas.quizzes.quiz import (
    QuizCreate, QuizUpdate, QuizResult, AnswerSubmit,
    QuizStatistics, LeaderboardEntry, AnswerDetail
)
from app.crud.quizzes import quiz as quiz_crud


class QuizService:
    """Service for handling quiz operations."""

    def create_quiz(self, db: Session, quiz_data: QuizCreate, user_id: int, user_role: str) -> Quiz:
        """Create new quiz (teacher/admin only)."""
        if user_role not in [UserRole.TEACHER.value, UserRole.ADMIN.value]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only teachers and admins can create quizzes"
            )
        
        try:
            return quiz_crud.create_quiz(db, quiz_data, user_id)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error creating quiz: {str(e)}"
            )

    def get_quiz(self, db: Session, quiz_id: int, user_id: int, user_role: str) -> Quiz:
        """Get quiz by ID."""
        quiz = quiz_crud.get_quiz(db, quiz_id)
        if not quiz:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Quiz not found"
            )
        
        # Check if user can access unpublished quiz
        if not quiz.is_published:
            if user_role not in [UserRole.TEACHER.value, UserRole.ADMIN.value]:
                if quiz.owner_id != user_id:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Cannot access unpublished quiz"
                    )
        
        return quiz

    def update_quiz(
        self,
        db: Session,
        quiz_id: int,
        quiz_update: QuizUpdate,
        user_id: int,
        user_role: str
    ) -> Quiz:
        """Update quiz (teacher/admin only)."""
        quiz = quiz_crud.get_quiz(db, quiz_id)
        if not quiz:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Quiz not found"
            )
        
        # Check ownership or admin
        if user_role != UserRole.ADMIN.value and quiz.owner_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to update this quiz"
            )
        
        try:
            return quiz_crud.update_quiz(db, quiz_id, quiz_update)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error updating quiz: {str(e)}"
            )

    def delete_quiz(self, db: Session, quiz_id: int, user_id: int, user_role: str) -> bool:
        """Delete quiz."""
        quiz = quiz_crud.get_quiz(db, quiz_id)
        if not quiz:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Quiz not found"
            )
        
        # Check ownership or admin
        if user_role != UserRole.ADMIN.value and quiz.owner_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to delete this quiz"
            )
        
        try:
            return quiz_crud.delete_quiz(db, quiz_id)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error deleting quiz: {str(e)}"
            )

    def start_quiz(self, db: Session, quiz_id: int, user_id: int) -> QuizAttempt:
        """Start a new quiz attempt."""
        quiz = quiz_crud.get_quiz(db, quiz_id)
        if not quiz:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Quiz not found"
            )
        
        if not quiz.is_published:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Quiz is not published"
            )
        
        # Check max attempts
        if quiz.max_attempts > 0:
            attempt_count = quiz_crud.count_user_attempts(db, user_id, quiz_id)
            if attempt_count >= quiz.max_attempts:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Maximum attempts ({quiz.max_attempts}) reached"
                )
        
        # Check for existing in-progress attempt
        existing_attempt = db.query(QuizAttempt).filter(
            QuizAttempt.quiz_id == quiz_id,
            QuizAttempt.user_id == user_id,
            QuizAttempt.status == AttemptStatus.IN_PROGRESS
        ).first()
        
        if existing_attempt:
            return existing_attempt
        
        try:
            return quiz_crud.create_attempt(db, quiz_id, user_id)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error starting quiz: {str(e)}"
            )

    def submit_answer(
        self,
        db: Session,
        attempt_id: int,
        answer_data: AnswerSubmit,
        user_id: int
    ):
        """Submit answer to question."""
        attempt = quiz_crud.get_attempt(db, attempt_id)
        if not attempt:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Quiz attempt not found"
            )
        
        if attempt.user_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to submit answer for this attempt"
            )
        
        if attempt.status != AttemptStatus.IN_PROGRESS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot submit answer to completed attempt"
            )
        
        try:
            return quiz_crud.submit_answer(db, attempt_id, answer_data)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error submitting answer: {str(e)}"
            )

    def complete_quiz(self, db: Session, attempt_id: int, user_id: int) -> QuizAttempt:
        """Complete quiz attempt."""
        attempt = quiz_crud.get_attempt(db, attempt_id)
        if not attempt:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Quiz attempt not found"
            )
        
        if attempt.user_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to complete this attempt"
            )
        
        if attempt.status != AttemptStatus.IN_PROGRESS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Attempt already completed"
            )
        
        try:
            return quiz_crud.complete_attempt(db, attempt_id)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error completing quiz: {str(e)}"
            )

    def get_quiz_results(
        self,
        db: Session,
        attempt_id: int,
        user_id: int,
        user_role: str
    ) -> QuizResult:
        """Get quiz results."""
        attempt = quiz_crud.get_attempt(db, attempt_id)
        if not attempt:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Quiz attempt not found"
            )
        
        # Check authorization
        if user_role not in [UserRole.TEACHER.value, UserRole.ADMIN.value]:
            if attempt.user_id != user_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Not authorized to view these results"
                )
        
        if attempt.status != AttemptStatus.COMPLETED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Quiz attempt not completed yet"
            )
        
        quiz = attempt.quiz
        passed = attempt.percentage >= quiz.passing_score
        
        # Prepare detailed answers
        answer_details = []
        for answer in attempt.answers:
            answer_detail = AnswerDetail(
                id=answer.id,
                attempt_id=answer.attempt_id,
                question_id=answer.question_id,
                answer_text=answer.answer_text,
                is_correct=answer.is_correct,
                points_earned=answer.points_earned,
                created_at=answer.created_at,
                question=answer.question,
                correct_answer=answer.question.correct_answer if quiz.show_correct_answers else None,
                explanation=answer.question.explanation if quiz.show_correct_answers else None
            )
            answer_details.append(answer_detail)
        
        return QuizResult(
            attempt=attempt,
            quiz=quiz,
            answers=answer_details,
            passed=passed,
            total_questions=len(quiz.questions),
            correct_answers=sum(1 for a in attempt.answers if a.is_correct)
        )

    def get_quiz_statistics(
        self,
        db: Session,
        quiz_id: int,
        user_id: int,
        user_role: str
    ) -> QuizStatistics:
        """Get quiz statistics (teacher/admin only)."""
        if user_role not in [UserRole.TEACHER.value, UserRole.ADMIN.value]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only teachers and admins can view statistics"
            )
        
        quiz = quiz_crud.get_quiz(db, quiz_id)
        if not quiz:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Quiz not found"
            )
        
        # Check ownership or admin
        if user_role != UserRole.ADMIN.value and quiz.owner_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to view statistics for this quiz"
            )
        
        try:
            stats = quiz_crud.get_quiz_statistics(db, quiz_id)
            
            return QuizStatistics(
                quiz_id=quiz_id,
                quiz_title=quiz.title,
                total_attempts=stats["total_attempts"],
                completed_attempts=stats["completed_attempts"],
                average_score=stats["average_score"],
                average_time_taken=stats["average_time_taken"],
                pass_rate=stats["pass_rate"],
                question_statistics=[]
            )
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error fetching statistics: {str(e)}"
            )
