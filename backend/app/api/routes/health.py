from fastapi import APIRouter
from app.services.claude_service import claude_service
from app.core.config import settings

router = APIRouter(prefix="/health", tags=["Health"])

@router.get("")
async def health_check():
    claude_ok = claude_service.is_available()
    return {
        "status": "healthy",
        "service": "Angkor Verse AI API",
        "claude_available": claude_ok,
        "model": settings.effective_model
    }
