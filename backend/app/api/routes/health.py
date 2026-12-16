from fastapi import APIRouter
from app.services.gemini_service import gemini_service
from app.core.config import settings

router = APIRouter(prefix="/health", tags=["Health"])

@router.get("")
async def health_check():
    gemini_ok = gemini_service.is_available()
    return {
        "status": "healthy",
        "service": "Angkor Verse AI API",
        "gemini_available": gemini_ok,
        "model": settings.effective_model,
        "fallback_models": settings.model_chain[1:]
    }
