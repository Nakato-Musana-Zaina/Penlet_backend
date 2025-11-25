# app/core/config.py 


from app.config import settings

# Core configuration
CORE_CONFIG = {
    "project_name": settings.PROJECT_NAME,
    "version": settings.VERSION,
    "description": settings.DESCRIPTION,
    "api_v1_prefix": settings.API_V1_STR,
}
