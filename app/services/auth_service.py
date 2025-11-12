# app/services/auth_service.py

from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.models.auth.user import User, UserRole
from app.schemas.auth.user import UserCreate, UserLogin, Token, UserUpdate
from app.core.security import (
    get_password_hash, 
    verify_password, 
    create_access_token, 
    create_refresh_token,
    verify_token
)
from typing import Optional


class AuthService:
    """Service for handling authentication operations."""

    def register_user(self, db: Session, user_data: UserCreate) -> Token:
        """Register a new user."""
        # Check if email already exists
        existing_user = db.query(User).filter(User.email == user_data.email).first()
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )
        
        # Check if username already exists
        existing_username = db.query(User).filter(User.username == user_data.username).first()
        if existing_username:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username already taken"
            )
        
        try:
            # Create new user
            hashed_password = get_password_hash(user_data.password)
            db_user = User(
                email=user_data.email,
                username=user_data.username,
                hashed_password=hashed_password,
                role=UserRole.STUDENT  # Default role
            )
            db.add(db_user)
            db.commit()
            db.refresh(db_user)
            
            # Generate tokens
            access_token = create_access_token(
                data={"sub": db_user.username, "user_id": db_user.id}
            )
            refresh_token = create_refresh_token(
                data={"sub": db_user.username, "user_id": db_user.id}
            )
            
            return Token(
                access_token=access_token,
                refresh_token=refresh_token
            )
        except Exception as e:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error creating user: {str(e)}"
            )

    def login_user(self, db: Session, credentials: UserLogin) -> Token:
        """Authenticate user and return tokens."""
        # Find user by username
        user = db.query(User).filter(User.username == credentials.username).first()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect username or password"
            )
        
        # Verify password
        if not verify_password(credentials.password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect username or password"
            )
        
        # Check if user is active
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is inactive"
            )
        
        # Generate tokens
        access_token = create_access_token(
            data={"sub": user.username, "user_id": user.id}
        )
        refresh_token = create_refresh_token(
            data={"sub": user.username, "user_id": user.id}
        )
        
        return Token(
            access_token=access_token,
            refresh_token=refresh_token
        )

    def refresh_token(self, db: Session, refresh_token: str) -> Token:
        """Generate new access token from refresh token."""
        try:
            # Verify refresh token
            payload = verify_token(refresh_token, token_type="refresh")
            username = payload.get("sub")
            user_id = payload.get("user_id")
            
            if not username or not user_id:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid token payload"
                )
            
            # Verify user still exists and is active
            user = db.query(User).filter(User.id == user_id).first()
            if not user or not user.is_active:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="User not found or inactive"
                )
            
            # Generate new tokens
            new_access_token = create_access_token(
                data={"sub": username, "user_id": user_id}
            )
            new_refresh_token = create_refresh_token(
                data={"sub": username, "user_id": user_id}
            )
            
            return Token(
                access_token=new_access_token,
                refresh_token=new_refresh_token
            )
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials"
            )

