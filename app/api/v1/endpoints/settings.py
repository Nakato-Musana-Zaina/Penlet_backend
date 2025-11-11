# app/api/v1/endpoints/settings.py 
from fastapi import APIRouter

router = APIRouter()

@router.get("/")
async def get_settings():
    return {"message": "Settings endpoint"}
