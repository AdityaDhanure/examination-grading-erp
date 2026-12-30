import logging

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.config.settings import settings
from app.database.session import engine


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/api/v1",
    tags=["System"],
)


@router.get("/health")
def health_check():

    return {
        "status": "healthy",
        "service": "examination-grading-backend",
        "version": settings.APP_VERSION,
    }


@router.get("/health/database")
def database_health_check():

    try:
        with engine.connect() as connection:

            result = connection.execute(
                text("SELECT 1")
            ).scalar_one()

        if result != 1:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Database health check failed",
            )

        return {
            "status": "healthy",
            "database": "PostgreSQL",
            "connection": "connected",
        }

    except SQLAlchemyError:

        logger.warning("Database health check failed")

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection unavailable",
        )