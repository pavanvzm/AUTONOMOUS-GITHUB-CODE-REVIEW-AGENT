"""FastAPI main application entry point."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, HTTPException, status
from fastapi.responses import JSONResponse

from app.config import settings
from app.security import validate_webhook_request
from app.github.webhooks import parse_pull_request_event
from app.services.review_service import review_service

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler for startup/shutdown events."""
    logger.info("Starting Reviewer API...")
    logger.info(f"Enabled LLM providers: {settings.get_enabled_llm_providers()}")
    logger.info(f"Default LLM provider: {settings.default_llm_provider}")
    
    # Validate configuration
    try:
        settings.validate_llm_keys()
        logger.info("LLM configuration validated successfully")
    except ValueError as e:
        logger.warning(f"LLM configuration issue: {e}")
    
    yield
    
    logger.info("Shutting down Reviewer API...")


# Create FastAPI application
app = FastAPI(
    title="Reviewer",
    description="Autonomous GitHub Code Review Agent",
    version="1.0.0",
    lifespan=lifespan
)


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "name": "Reviewer",
        "description": "Autonomous GitHub Code Review Agent",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "llm_providers": settings.get_enabled_llm_providers()
    }


@app.post("/webhook")
async def github_webhook(request: Request):
    """
    Handle GitHub webhook events.
    
    This endpoint receives pull_request events from GitHub and triggers
    the autonomous review workflow.
    """
    # Get headers
    headers = dict(request.headers)
    
    # Get raw body for signature validation
    body = await request.body()
    
    # Validate webhook signature
    try:
        validate_webhook_request(headers, body)
    except HTTPException as e:
        logger.warning(f"Webhook validation failed: {e.detail}")
        raise e
    
    # Parse JSON payload
    try:
        payload = await request.json()
    except Exception as e:
        logger.error(f"Failed to parse webhook payload: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid JSON payload"
        )
    
    # Check event type
    event = headers.get("X-GitHub-Event", "")
    if event != "pull_request":
        logger.info(f"Ignoring non-PR event: {event}")
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={"message": f"Ignored event type: {event}"}
        )
    
    logger.info(f"Received pull_request webhook: {payload.get('action', 'unknown')}")
    
    # Process the webhook
    try:
        result = await review_service.process_webhook(payload)
        
        if result.get("success"):
            logger.info(f"Review initiated successfully: {result}")
            return JSONResponse(
                status_code=status.HTTP_200_OK,
                content={
                    "message": "Review initiated",
                    "details": result
                }
            )
        else:
            logger.warning(f"Review processing returned failure: {result}")
            return JSONResponse(
                status_code=status.HTTP_200_OK,
                content={
                    "message": "Review skipped",
                    "reason": result.get("reason", "Unknown")
                }
            )
    
    except Exception as e:
        logger.exception(f"Error processing webhook: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal error: {str(e)}"
        )


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=True
    )
