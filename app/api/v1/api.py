# app/api/v1/api.py

from fastapi import APIRouter

# Import all endpoint modules
from app.api.v1.endpoints import (
    auth, dashboard, notes, timetable, chatbot, chatroom, 
    quizzes, videos, games, alarms, camscanner, resources_3d, 
    flashcards, notifications, analytics, search, subjects, 
    reports, settings, files, system
)

api_router = APIRouter()

# Include all endpoints
api_router.include_router(auth.router, tags=["auth"])
# api_router.include_router(dashboard.router, tags=["dashboard"])
# api_router.include_router(notes.router, tags=["notes"])
# api_router.include_router(timetable.router, tags=["timetable"])
# api_router.include_router(chatbot.router, tags=["chatbot"])
# api_router.include_router(chatroom.router, tags=["chatroom"])
# api_router.include_router(quizzes.router, tags=["quizzes"])
# api_router.include_router(videos.router, tags=["videos"])
# api_router.include_router(games.router, tags=["games"])
# api_router.include_router(alarms.router, tags=["alarms"])
# api_router.include_router(camscanner.router, tags=["camscanner"])
# api_router.include_router(resources_3d.router, tags=["resources_3d"])
# api_router.include_router(flashcards.router, tags=["flashcards"])
# api_router.include_router(notifications.router, tags=["notifications"])
# api_router.include_router(analytics.router, tags=["analytics"])
# api_router.include_router(search.router, tags=["search"])
# api_router.include_router(subjects.router, tags=["subjects"])
# api_router.include_router(reports.router, tags=["reports"])
# api_router.include_router(settings.router, tags=["settings"])
# api_router.include_router(files.router, tags=["files"])
# api_router.include_router(system.router, tags=["system"])