"""GitHub API client with App authentication."""

import logging
import time
from typing import Any, Optional

import httpx
import jwt
from cryptography.hazmat.primitives import serialization

from app.config import settings

logger = logging.getLogger(__name__)


class GitHubClient:
    """GitHub API client using GitHub App authentication."""
    
    BASE_URL = "https://api.github.com"
    
    def __init__(self):
        self.app_id = settings.github_app_id
        self.installation_id = settings.github_installation_id
        self.private_key = settings.github_private_key
        self._installation_token: Optional[str] = None
        self._token_expires_at: float = 0
    
    def _generate_jwt(self) -> str:
        """Generate a JWT for GitHub App authentication."""
        now = int(time.time())
        payload = {
            "iat": now,
            "exp": now + (10 * 60),  # 10 minutes
            "iss": self.app_id
        }
        
        pem_key = serialization.load_pem_private_key(
            self.private_key.encode("utf-8"),
            password=None
        )
        
        return jwt.encode(payload, pem_key, algorithm="RS256")
    
    async def _get_installation_token(self) -> str:
        """Get or refresh the installation access token."""
        if self._installation_token and time.time() < self._token_expires_at:
            return self._installation_token
        
        logger.info("Refreshing GitHub installation token...")
        
        app_jwt = self._generate_jwt()
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.BASE_URL}/app/installations/{self.installation_id}/access_tokens",
                headers={
                    "Authorization": f"Bearer {app_jwt}",
                    "Accept": "application/vnd.github.v3+json"
                },
                timeout=30.0
            )
            
            if response.status_code != 201:
                raise Exception(f"Failed to get installation token: {response.text}")
            
            data = response.json()
            self._installation_token = data["token"]
            # Token expires in 1 hour, refresh 5 minutes early
            self._token_expires_at = time.time() + (55 * 60)
            
            logger.info("Installation token refreshed successfully")
            return self._installation_token
    
    async def _request(
        self,
        method: str,
        endpoint: str,
        **kwargs: Any
    ) -> httpx.Response:
        """Make an authenticated request to the GitHub API."""
        token = await self._get_installation_token()
        
        async with httpx.AsyncClient() as client:
            headers = kwargs.pop("headers", {})
            headers.update({
                "Authorization": f"token {token}",
                "Accept": "application/vnd.github.v3+json"
            })
            
            response = await client.request(
                method,
                f"{self.BASE_URL}{endpoint}",
                headers=headers,
                **kwargs
            )
            
            # Handle rate limiting
            if response.status_code == 403:
                remaining = response.headers.get("X-RateLimit-Remaining", "0")
                if remaining == "0":
                    reset_time = response.headers.get("X-RateLimit-Reset", "")
                    logger.warning(f"Rate limit exceeded. Reset at: {reset_time}")
            
            return response
    
    async def get_pull_request(
        self,
        owner: str,
        repo: str,
        pr_number: int
    ) -> dict[str, Any]:
        """Get details of a specific pull request."""
        logger.info(f"Fetching PR #{pr_number} from {owner}/{repo}")
        
        response = await self._request(
            "GET",
            f"/repos/{owner}/{repo}/pulls/{pr_number}"
        )
        
        if response.status_code != 200:
            raise Exception(f"Failed to get PR: {response.status_code} - {response.text}")
        
        return response.json()
    
    async def get_pull_request_diff(
        self,
        owner: str,
        repo: str,
        pr_number: int
    ) -> dict[str, Any]:
        """Get the diff content and file list for a pull request."""
        logger.info(f"Fetching diff for PR #{pr_number} from {owner}/{repo}")
        
        # Get PR details
        pr_data = await self.get_pull_request(owner, repo, pr_number)
        
        # Get diff content
        response = await self._request(
            "GET",
            f"/repos/{owner}/{repo}/pulls/{pr_number}",
            params={"mediaType": "diff"}
        )
        
        if response.status_code != 200:
            raise Exception(f"Failed to get diff: {response.status_code} - {response.text}")
        
        diff_content = response.text
        
        # Extract file names from PR data
        files = [file["filename"] for file in pr_data.get("files", [])]
        
        return {
            "diff": diff_content,
            "files": files,
            "pr_title": pr_data.get("title", ""),
            "pr_body": pr_data.get("body", "")
        }
    
    async def post_comment(
        self,
        owner: str,
        repo: str,
        issue_number: int,
        body: str
    ) -> dict[str, Any]:
        """Post a comment to a pull request (issues endpoint)."""
        logger.info(f"Posting comment to PR #{issue_number} in {owner}/{repo}")
        
        response = await self._request(
            "POST",
            f"/repos/{owner}/{repo}/issues/{issue_number}/comments",
            json={"body": body}
        )
        
        if response.status_code not in [201, 200]:
            error_msg = f"Failed to post comment: {response.status_code} - {response.text}"
            logger.error(error_msg)
            return {"success": False, "error": error_msg}
        
        result = response.json()
        logger.info(f"Comment posted successfully: {result.get('html_url')}")
        
        return {
            "success": True,
            "comment_id": result.get("id"),
            "url": result.get("html_url")
        }
    
    async def create_review(
        self,
        owner: str,
        repo: str,
        pr_number: int,
        body: str,
        event: str = "COMMENT"
    ) -> dict[str, Any]:
        """Create a code review on a pull request."""
        logger.info(f"Creating review on PR #{pr_number} in {owner}/{repo}")
        
        response = await self._request(
            "POST",
            f"/repos/{owner}/{repo}/pulls/{pr_number}/reviews",
            json={"body": body, "event": event}
        )
        
        if response.status_code not in [200, 201]:
            error_msg = f"Failed to create review: {response.status_code} - {response.text}"
            logger.error(error_msg)
            return {"success": False, "error": error_msg}
        
        result = response.json()
        logger.info(f"Review created successfully: {result.get('html_url')}")
        
        return {
            "success": True,
            "review_id": result.get("id"),
            "url": result.get("html_url")
        }
