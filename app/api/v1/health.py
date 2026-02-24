"""
AI CFO - Health Check API Routes

Endpoints:
- GET /health - Basic health check
- GET /ready - Database readiness check
"""
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db
from app.config import get_settings

router = APIRouter(tags=["Health"])
settings = get_settings()


@router.get("/health")
async def health_check():
    """
    Basic health check.
    Returns OK if the service is running.
    """
    return {
        "status": "healthy",
        "service": settings.app_name,
        "version": settings.app_version,
    }


@router.get("/ready")
async def readiness_check(db: Session = Depends(get_db)):
    """
    Readiness check.
    Verifies database connectivity.
    """
    try:
        # Test database connection
        db.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception as e:
        db_status = f"error: {str(e)}"
    
    is_ready = db_status == "connected"
    
    return {
        "status": "ready" if is_ready else "not_ready",
        "checks": {
            "database": db_status,
        }
    }
