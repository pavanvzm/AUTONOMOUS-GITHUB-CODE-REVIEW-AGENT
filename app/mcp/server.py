"""MCP server implementation for GitHub operations."""

import asyncio
import logging
from typing import Any

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

from app.github.client import GitHubClient
from app.config import settings

logger = logging.getLogger(__name__)

# Create MCP server instance
mcp_server = Server("github-reviewer")


@mcp_server.list_tools()
async def list_tools() -> list[Tool]:
    """List available MCP tools."""
    return [
        Tool(
            name="get_pr_diff",
            description="Fetch the diff content and file list for a specific pull request",
            inputSchema={
                "type": "object",
                "properties": {
                    "owner": {"type": "string", "description": "Repository owner"},
                    "repo": {"type": "string", "description": "Repository name"},
                    "pr_number": {"type": "integer", "description": "Pull request number"}
                },
                "required": ["owner", "repo", "pr_number"]
            }
        ),
        Tool(
            name="post_pr_review",
            description="Post a review comment to a pull request",
            inputSchema={
                "type": "object",
                "properties": {
                    "owner": {"type": "string", "description": "Repository owner"},
                    "repo": {"type": "string", "description": "Repository name"},
                    "pr_number": {"type": "integer", "description": "Pull request number"},
                    "body": {"type": "string", "description": "Review comment body"}
                },
                "required": ["owner", "repo", "pr_number", "body"]
            }
        ),
        Tool(
            name="get_pr_details",
            description="Get detailed information about a pull request",
            inputSchema={
                "type": "object",
                "properties": {
                    "owner": {"type": "string", "description": "Repository owner"},
                    "repo": {"type": "string", "description": "Repository name"},
                    "pr_number": {"type": "integer", "description": "Pull request number"}
                },
                "required": ["owner", "repo", "pr_number"]
            }
        )
    ]


@mcp_server.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
    """Handle tool calls."""
    logger.info(f"MCP tool called: {name} with args: {arguments}")
    
    try:
        # Initialize GitHub client
        gh_client = GitHubClient()
        
        if name == "get_pr_diff":
            result = await gh_client.get_pull_request_diff(
                owner=arguments["owner"],
                repo=arguments["repo"],
                pr_number=arguments["pr_number"]
            )
            return [TextContent(type="text", text=str(result))]
            
        elif name == "post_pr_review":
            result = await gh_client.post_comment(
                owner=arguments["owner"],
                repo=arguments["repo"],
                issue_number=arguments["pr_number"],
                body=arguments["body"]
            )
            return [TextContent(type="text", text=str(result))]
            
        elif name == "get_pr_details":
            result = await gh_client.get_pull_request(
                owner=arguments["owner"],
                repo=arguments["repo"],
                pr_number=arguments["pr_number"]
            )
            return [TextContent(type="text", text=str(result))]
            
        else:
            raise ValueError(f"Unknown tool: {name}")
            
    except Exception as e:
        logger.error(f"MCP tool error: {e}")
        return [TextContent(type="text", text=f"Error: {str(e)}")]


async def run_mcp_server():
    """Run the MCP server using stdio transport."""
    logger.info("Starting MCP server...")
    
    async with stdio_server() as (read_stream, write_stream):
        await mcp_server.run(
            read_stream,
            write_stream,
            mcp_server.create_initialization_options()
        )


if __name__ == "__main__":
    logging.basicConfig(level=getattr(logging, settings.log_level))
    asyncio.run(run_mcp_server())
