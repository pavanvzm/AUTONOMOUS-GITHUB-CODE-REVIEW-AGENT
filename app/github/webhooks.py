"""GitHub webhook payload parsing utilities."""

import logging
from typing import Any, Optional

logger = logging.getLogger(__name__)


def parse_pull_request_event(payload: dict[str, Any]) -> Optional[dict[str, Any]]:
    """
    Parse a GitHub pull_request webhook event.
    
    Args:
        payload: The parsed JSON webhook payload.
        
    Returns:
        Dictionary with extracted PR information, or None if invalid.
    """
    action = payload.get("action")
    
    # Only process specific actions
    valid_actions = ["opened", "synchronize", "reopened"]
    if action not in valid_actions:
        logger.info(f"Skipping PR event with action: {action}")
        return None
    
    pull_request = payload.get("pull_request", {})
    repository = payload.get("repository", {})
    
    if not pull_request or not repository:
        logger.warning("Invalid payload: missing pull_request or repository")
        return None
    
    return {
        "action": action,
        "repo_owner": repository.get("owner", {}).get("login"),
        "repo_name": repository.get("name"),
        "pr_number": pull_request.get("number"),
        "pr_title": pull_request.get("title"),
        "pr_body": pull_request.get("body"),
        "pr_state": pull_request.get("state"),
        "sender": payload.get("sender", {}).get("login")
    }


def validate_pr_event(event_data: Optional[dict[str, Any]]) -> bool:
    """
    Validate that the extracted event data has all required fields.
    
    Args:
        event_data: Parsed event data dictionary.
        
    Returns:
        True if valid, False otherwise.
    """
    if not event_data:
        return False
    
    required_fields = ["repo_owner", "repo_name", "pr_number", "pr_title"]
    
    for field in required_fields:
        if not event_data.get(field):
            logger.warning(f"Missing required field: {field}")
            return False
    
    return True
