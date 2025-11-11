from fastapi import HTTPException
from pydantic import BaseModel
from typing import List, Optional

class ErrorResponse(BaseModel):
    success: bool = False
    error: dict

class ErrorDetail(BaseModel):
    field: Optional[str] = None
    issue: str

class StandardError(HTTPException):
    def __init__(self, code: str, message: str, details: List[ErrorDetail] = None):
        detail = {
            "code": code,
            "message": message,
            "details": [d.dict(exclude_none=True) for d in details] if details else []
        }
        super().__init__(status_code=400, detail=detail)

class UnauthorizedError(StandardError):
    def __init__(self, message: str = "Authentication required"):
        super().__init__("UNAUTHORIZED", message)

class ForbiddenError(StandardError):
    def __init__(self, message: str = "Insufficient permissions"):
        super().__init__("FORBIDDEN", message)

class NotFoundError(StandardError):
    def __init__(self, message: str = "Resource not found"):
        super().__init__("NOT_FOUND", message)

class ConflictError(StandardError):
    def __init__(self, message: str = "Conflict with existing data"):
        super().__init__("CONFLICT", message)

class UnprocessableEntityError(StandardError):
    def __init__(self, message: str = "Validation failed"):
        super().__init__("UNPROCESSABLE_ENTITY", message)