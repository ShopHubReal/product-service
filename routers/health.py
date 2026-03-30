"""
Health check endpoints.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from datetime import datetime

from database import get_db
from models.schemas import HealthResponse
from config import config
from services.events import event_publisher
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def health_check(db: Session = Depends(get_db)):
    """
    Health check endpoint.
    Checks database and RabbitMQ connectivity.
    """
    # Check database
    db_status = "healthy"
    try:
        db.execute("SELECT 1")
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        db_status = "unhealthy"

    # Check RabbitMQ
    rabbitmq_status = "healthy"
    try:
        if event_publisher.connection is None or event_publisher.connection.is_closed:
            rabbitmq_status = "unhealthy"
    except Exception as e:
        logger.error(f"RabbitMQ health check failed: {e}")
        rabbitmq_status = "unhealthy"

    return HealthResponse(
        status="healthy" if db_status == "healthy" and rabbitmq_status == "healthy" else "degraded",
        service=config.APP_NAME,
        version=config.VERSION,
        timestamp=datetime.utcnow(),
        database=db_status,
        rabbitmq=rabbitmq_status
    )


@router.get("/ready")
def readiness_check(db: Session = Depends(get_db)):
    """
    Kubernetes readiness probe.
    Returns 200 if service is ready to accept traffic.
    """
    try:
        db.execute("SELECT 1")
        return {"status": "ready"}
    except Exception as e:
        logger.error(f"Readiness check failed: {e}")
        return {"status": "not ready"}, 503


@router.get("/live")
def liveness_check():
    """
    Kubernetes liveness probe.
    Returns 200 if service is alive.
    """
    return {"status": "alive"}
