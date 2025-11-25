# tests/test_quizzes.py

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from datetime import datetime

from app.main import app
from app.db.base import Base
from app.db.session import get_db
from app.models.auth.user import User, UserRole
from app.models.quizzes.quiz import Quiz, Question, QuizAttempt
from app.core.security import get_password_hash, create_access_token

# Test database setup
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)


def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


@pytest.fixture
def test_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def test_teacher(test_db):
    db = TestingSessionLocal()
    user = User(
        email="teacher@test.com",
        username="teacher",
        hashed_password=get_password_hash("password123"),
        role=UserRole.TEACHER,
        is_active=True
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token(data={"sub": user.username, "user_id": user.id})
    return {"user": user, "token": token}


@pytest.fixture
def test_student(test_db):
    db = TestingSessionLocal()
    user = User(
        email="student@test.com",
        username="student",
        hashed_password=get_password_hash("password123"),
        role=UserRole.STUDENT,
        is_active=True
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token(data={"sub": user.username, "user_id": user.id})
    return {"user": user, "token": token}


@pytest.fixture
def test_quiz(test_db, test_teacher):
    db = TestingSessionLocal()
    quiz = Quiz(
        title="Test Quiz",
        description="Test Description",
        subject="Mathematics",
        curriculum="CBSE",
        difficulty="medium",
        time_limit=30,
        passing_score=60.0,
        is_published=True,
        owner_id=test_teacher["user"].id
    )
    db.add(quiz)
    db.commit()
    db.refresh(quiz)
    
    # Add questions
    questions_data = [
        {
            "question_text": "What is 2+2?",
            "question_type": "multiple_choice",
            "options": {"A": "3", "B": "4", "C": "5", "D": "6"},
            "correct_answer": "B",
            "points": 1.0,
            "order": 1
        },
        {
            "question_text": "What is 5*5?",
            "question_type": "short_answer",
            "correct_answer": "25",
            "points": 1.0,
            "order": 2
        }
    ]
    
    for q_data in questions_data:
        question = Question(quiz_id=quiz.id, **q_data)
        db.add(question)
    
    db.commit()
    return quiz


class TestQuizList:
    def test_list_quizzes(self, test_db, test_quiz, test_student):
        """Test listing all quizzes"""
        headers = {"Authorization": f"Bearer {test_student['token']}"}
        response = client.get("/api/v1/quizzes/", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert len(data) > 0
        assert data[0]["title"] == "Test Quiz"

    def test_filter_by_subject(self, test_db, test_quiz, test_student):
        """Test filtering quizzes by subject"""
        headers = {"Authorization": f"Bearer {test_student['token']}"}
        response = client.get("/api/v1/quizzes/?subject=Mathematics", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert len(data) > 0
        assert all(q["subject"] == "Mathematics" for q in data)

    def test_filter_by_curriculum(self, test_db, test_quiz, test_student):
        """Test filtering by curriculum"""
        headers = {"Authorization": f"Bearer {test_student['token']}"}
        response = client.get("/api/v1/quizzes/?curriculum=CBSE", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert all(q["curriculum"] == "CBSE" for q in data)


class TestQuizCreation:
    def test_create_quiz_as_teacher(self, test_db, test_teacher):
        """Test quiz creation by teacher"""
        headers = {"Authorization": f"Bearer {test_teacher['token']}"}
        quiz_data = {
            "title": "New Quiz",
            "description": "Test quiz",
            "subject": "Science",
            "difficulty": "easy",
            "is_published": True,
            "questions": [
                {
                    "question_text": "Test question?",
                    "question_type": "multiple_choice",
                    "options": {"A": "Option 1", "B": "Option 2"},
                    "correct_answer": "A",
                    "points": 1.0,
                    "order": 1
                }
            ]
        }
        response = client.post("/api/v1/quizzes/", json=quiz_data, headers=headers)
        assert response.status_code == 201
        data = response.json()
        assert data["title"] == "New Quiz"
        assert len(data["questions"]) == 1

    def test_create_quiz_as_student_fails(self, test_db, test_student):
        """Test that students cannot create quizzes"""
        headers = {"Authorization": f"Bearer {test_student['token']}"}
        quiz_data = {
            "title": "Student Quiz",
            "questions": []
        }
        response = client.post("/api/v1/quizzes/", json=quiz_data, headers=headers)
        assert response.status_code == 403

    def test_create_quiz_validation(self, test_db, test_teacher):
        """Test quiz validation"""
        headers = {"Authorization": f"Bearer {test_teacher['token']}"}
        quiz_data = {
            "title": "",  # Invalid: empty title
            "questions": []
        }
        response = client.post("/api/v1/quizzes/", json=quiz_data, headers=headers)
        assert response.status_code == 422


class TestQuizRetrieval:
    def test_get_quiz_valid_id(self, test_db, test_quiz, test_student):
        """Test retrieving quiz with valid ID"""
        headers = {"Authorization": f"Bearer {test_student['token']}"}
        response = client.get(f"/api/v1/quizzes/{test_quiz.id}", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == test_quiz.id
        assert data["title"] == test_quiz.title

    def test_get_quiz_invalid_id(self, test_db, test_student):
        """Test retrieving quiz with invalid ID"""
        headers = {"Authorization": f"Bearer {test_student['token']}"}
        response = client.get("/api/v1/quizzes/99999", headers=headers)
        assert response.status_code == 404


class TestQuizUpdate:
    def test_update_quiz_as_owner(self, test_db, test_quiz, test_teacher):
        """Test updating quiz as owner"""
        headers = {"Authorization": f"Bearer {test_teacher['token']}"}
        update_data = {"title": "Updated Quiz Title"}
        response = client.put(
            f"/api/v1/quizzes/{test_quiz.id}",
            json=update_data,
            headers=headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "Updated Quiz Title"

    def test_update_quiz_unauthorized(self, test_db, test_quiz, test_student):
        """Test that students cannot update quizzes"""
        headers = {"Authorization": f"Bearer {test_student['token']}"}
        update_data = {"title": "Hacked Title"}
        response = client.put(
            f"/api/v1/quizzes/{test_quiz.id}",
            json=update_data,
            headers=headers
        )
        assert response.status_code == 403


class TestQuizDeletion:
    def test_delete_quiz(self, test_db, test_quiz, test_teacher):
        """Test quiz deletion"""
        headers = {"Authorization": f"Bearer {test_teacher['token']}"}
        response = client.delete(f"/api/v1/quizzes/{test_quiz.id}", headers=headers)
        assert response.status_code == 204
        
        # Verify deletion
        response = client.get(f"/api/v1/quizzes/{test_quiz.id}", headers=headers)
        assert response.status_code == 404


class TestQuizAttempts:
    def test_start_quiz(self, test_db, test_quiz, test_student):
        """Test starting a quiz attempt"""
        headers = {"Authorization": f"Bearer {test_student['token']}"}
        response = client.post(f"/api/v1/quizzes/{test_quiz.id}/start", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert data["quiz_id"] == test_quiz.id
        assert data["status"] == "in_progress"

    def test_submit_answer(self, test_db, test_quiz, test_student):
        """Test submitting an answer"""
        headers = {"Authorization": f"Bearer {test_student['token']}"}
        
        # Start quiz
        start_response = client.post(f"/api/v1/quizzes/{test_quiz.id}/start", headers=headers)
        attempt_id = start_response.json()["id"]
        
        # Get first question
        quiz_response = client.get(f"/api/v1/quizzes/{test_quiz.id}", headers=headers)
        question_id = quiz_response.json()["questions"][0]["id"]
        
        # Submit answer
        answer_data = {
            "question_id": question_id,
            "answer_text": "B"
        }
        response = client.post(
            f"/api/v1/quizzes/attempts/{attempt_id}/answer",
            json=answer_data,
            headers=headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["is_correct"] == True

    def test_complete_quiz(self, test_db, test_quiz, test_student):
        """Test completing a quiz"""
        headers = {"Authorization": f"Bearer {test_student['token']}"}
        
        # Start quiz
        start_response = client.post(f"/api/v1/quizzes/{test_quiz.id}/start", headers=headers)
        attempt_id = start_response.json()["id"]
        
        # Complete quiz
        response = client.post(
            f"/api/v1/quizzes/attempts/{attempt_id}/submit",
            headers=headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "completed"
        assert "percentage" in data


class TestQuizResults:
    def test_get_results(self, test_db, test_quiz, test_student):
        """Test getting quiz results"""
        headers = {"Authorization": f"Bearer {test_student['token']}"}
        
        # Start and complete quiz
        start_response = client.post(f"/api/v1/quizzes/{test_quiz.id}/start", headers=headers)
        attempt_id = start_response.json()["id"]
        client.post(f"/api/v1/quizzes/attempts/{attempt_id}/submit", headers=headers)
        
        # Get results
        response = client.get(
            f"/api/v1/quizzes/attempts/{attempt_id}/results",
            headers=headers
        )
        assert response.status_code == 200
        data = response.json()
        assert "attempt" in data
        assert "quiz" in data
        assert "passed" in data


class TestQuizHistory:
    def test_get_user_attempts(self, test_db, test_quiz, test_student):
        """Test retrieving user's quiz history"""
        headers = {"Authorization": f"Bearer {test_student['token']}"}
        
        # Create an attempt
        client.post(f"/api/v1/quizzes/{test_quiz.id}/start", headers=headers)
        
        # Get history
        response = client.get("/api/v1/quizzes/attempts/", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert len(data) > 0


class TestLeaderboard:
    def test_get_leaderboard(self, test_db, test_quiz, test_student):
        """Test quiz leaderboard"""
        headers = {"Authorization": f"Bearer {test_student['token']}"}
        response = client.get(f"/api/v1/quizzes/{test_quiz.id}/leaderboard", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)


class TestPracticeQuestions:
    def test_get_practice_questions(self, test_db, test_student):
        """Test getting practice questions"""
        headers = {"Authorization": f"Bearer {test_student['token']}"}
        response = client.get("/api/v1/quizzes/practice/", headers=headers)
        assert response.status_code == 200


class TestQuizStatistics:
    def test_get_statistics_as_teacher(self, test_db, test_quiz, test_teacher):
        """Test getting quiz statistics as teacher"""
        headers = {"Authorization": f"Bearer {test_teacher['token']}"}
        response = client.get(
            f"/api/v1/quizzes/{test_quiz.id}/statistics",
            headers=headers
        )
        assert response.status_code == 200
        data = response.json()
        assert "total_attempts" in data
        assert "average_score" in data

    def test_get_statistics_as_student_fails(self, test_db, test_quiz, test_student):
        """Test that students cannot view statistics"""
        headers = {"Authorization": f"Bearer {test_student['token']}"}
        response = client.get(
            f"/api/v1/quizzes/{test_quiz.id}/statistics",
            headers=headers
        )
        assert response.status_code == 403

