"""Core review orchestration service."""

import logging
from typing import Any, Optional

from app.graph.state import ReviewState
from app.graph.workflow import review_workflow
from app.github.webhooks import parse_pull_request_event, validate_pr_event

logger = logging.getLogger(__name__)


class ReviewService:
    """Service for orchestrating PR reviews using LangGraph."""
    
    def __init__(self):
        self.workflow = review_workflow
    
    async def process_webhook(self, payload: dict[str, Any]) -> dict[str, Any]:
        """
        Process a GitHub webhook payload and trigger a review.
        
        Args:
            payload: Parsed JSON webhook payload.
            
        Returns:
            Result dictionary with status and details.
        """
        # Parse the event
        event_data = parse_pull_request_event(payload)
        
        if not event_data:
            return {
                "success": False,
                "reason": "Event action not supported or invalid payload"
            }
        
        if not validate_pr_event(event_data):
            return {
                "success": False,
                "reason": "Missing required fields in event data"
            }
        
        logger.info(
            f"Processing PR #{event_data['pr_number']} "
            f"in {event_data['repo_owner']}/{event_data['repo_name']}"
        )
        
        # Initialize state
        initial_state: ReviewState = {
            "repo_owner": event_data["repo_owner"],
            "repo_name": event_data["repo_name"],
            "pr_number": event_data["pr_number"],
            "pr_title": event_data["pr_title"],
            "pr_body": event_data.get("pr_body"),
            "diff_content": "",
            "files_changed": [],
            "chunks": [],
            "current_chunk_index": 0,
            "review_findings": [],
            "current_analysis": None,
            "llm_provider_used": None,
            "has_more_chunks": False,
            "retry_count": 0,
            "error_message": None,
            "final_review_comment": None,
            "status": "pending"
        }
        
        try:
            # Run the workflow
            result = await self.workflow.ainvoke(initial_state)
            
            if result.get("status") == "completed":
                logger.info(f"Review completed for PR #{event_data['pr_number']}")
                return {
                    "success": True,
                    "status": "completed",
                    "provider_used": result.get("llm_provider_used"),
                    "files_reviewed": len(result.get("files_changed", []))
                }
            else:
                logger.warning(f"Review failed: {result.get('error_message')}")
                return {
                    "success": False,
                    "status": result.get("status"),
                    "error": result.get("error_message")
                }
                
        except Exception as e:
            logger.exception(f"Workflow execution failed: {e}")
            return {
                "success": False,
                "status": "failed",
                "error": str(e)
            }


# Global service instance
review_service = ReviewService()
