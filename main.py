"""
Product Service - FastAPI Application
Fashion marketplace product catalog management service.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging

from config import config
from database import init_db
from routers import products, variants, health
from services.events import event_publisher

# Configure logging
logging.basicConfig(
    level=logging.INFO if not config.DEBUG else logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for startup and shutdown events.
    """
    # Startup
    logger.info(f"Starting {config.APP_NAME} v{config.VERSION}")
    logger.info(f"Environment: {'DEBUG' if config.DEBUG else 'PRODUCTION'}")

    # Initialize database tables
    try:
        init_db()
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")

    # Test RabbitMQ connection
    try:
        if event_publisher.connection and not event_publisher.connection.is_closed:
            logger.info("RabbitMQ connection established")
        else:
            logger.warning("RabbitMQ connection not available")
    except Exception as e:
        logger.error(f"RabbitMQ connection error: {e}")

    yield

    # Shutdown
    logger.info("Shutting down Product Service")
    try:
        event_publisher.close()
    except Exception as e:
        logger.error(f"Error closing RabbitMQ connection: {e}")


# Create FastAPI application
app = FastAPI(
    title=config.APP_NAME,
    version=config.VERSION,
    description="Product catalog management service for ShopHub fashion marketplace",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health.router, tags=["Health"])
app.include_router(products.router, prefix="/api/products", tags=["Products"])
app.include_router(variants.router, prefix="/api/products", tags=["Variants"])


@app.get("/")
def root():
    """Root endpoint."""
    return {
        "service": config.APP_NAME,
        "version": config.VERSION,
        "status": "running",
        "docs": "/docs"
    }


if __name__ == "__main__":
    import uvicorn

    logger.info(f"Starting server on {config.HOST}:{config.PORT}")
    uvicorn.run(
        "main:app",
        host=config.HOST,
        port=config.PORT,
        reload=config.DEBUG,
        log_level="debug" if config.DEBUG else "info"
    )
