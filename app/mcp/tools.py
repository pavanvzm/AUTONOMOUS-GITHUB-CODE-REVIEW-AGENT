"""MCP tool wrappers for use in LangGraph nodes."""

import logging
import httpx
from typing import Any

from app.config import settings

logger = logging.getLogger(__name__)


async def get_pr_diff_tool(
    owner: str,
    repo: str,
    pr_number: int
) -> dict[str, Any]:
    """
    Call the MCP server to get PR diff.
    
    This is a direct HTTP call to the MCP server for use within LangGraph nodes.
    In a production setup with proper MCP client integration, this would use the MCP protocol.
    For simplicity and reliability, we're using direct GitHub API calls here.
    """
    from app.github.client import GitHubClient
    
    gh_client = GitHubClient()
    return await gh_client.get_pull_request_diff(owner, repo, pr_number)


async def post_pr_review_tool(
    owner: str,
    repo: str,
    pr_number: int,
    body: str
) -> dict[str, Any]:
    """
    Call the MCP server to post a PR review comment.
    
    Similar to get_pr_diff_tool, this uses direct GitHub API for reliability.
    """
    from app.github.client import GitHubClient
    
    gh_client = GitHubClient()
    return await gh_client.post_comment(owner, repo, pr_number, body)


async def get_pr_details_tool(
    owner: str,
    repo: str,
    pr_number: int
) -> dict[str, Any]:
    """
    Call the MCP server to get PR details.
    """
    from app.github.client import GitHubClient
    
    gh_client = GitHubClient()
    return await gh_client.get_pull_request(owner, repo, pr_number)
