# app/config.py
try:
    from pydantic_settings import BaseSettings
except ImportError:
    from pydantic import BaseSettings
from typing import List

class Settings(BaseSettings):
    PROJECT_NAME: str = "Penlet API"
    VERSION: str = "1.0.0"
    DESCRIPTION: str = "A comprehensive educational platform API"
    API_V1_STR: str = "/api/v1"
    
    # Database
    DATABASE_URL: str
    
    # JWT
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # Email
    EMAIL_HOST: str
    EMAIL_PORT: int
    EMAIL_USERNAME: str
    EMAIL_PASSWORD: str
    
    # Redis
    REDIS_URL: str
    
    # File Uploads
    UPLOAD_FOLDER: str = "uploads"
    MAX_FILE_SIZE: int = 10485760  # 10MB
    
    # Origins
    ALLOWED_ORIGINS: List[str] = ["http://localhost", "http://localhost:3000"]
    
    class Config:
        env_file = ".env"
        case_sensitive = True


    # Application
    APP_NAME: str = "Study App"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    
    # Database
    DATABASE_URL: str = "sqlite:///./app.db"
    
    # Security
    SECRET_KEY: str = "your-secret-key-change-this-in-production"
    REFRESH_SECRET_KEY: str = "your-refresh-secret-key-change-this-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # CORS
    BACKEND_CORS_ORIGINS: list = ["http://localhost:3000", "http://localhost:8000"]
    
    # # Email (for future email verification)
    # SMTP_HOST: Optional[str] = None
    # SMTP_PORT: Optional[int] = None
    # SMTP_USER: Optional[str] = None
    # SMTP_PASSWORD: Optional[str] = None
    # EMAILS_FROM_EMAIL: Optional[str] = None
    
   
        

settings = Settings()