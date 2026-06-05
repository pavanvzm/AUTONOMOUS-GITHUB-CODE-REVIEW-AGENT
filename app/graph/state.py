"""LangGraph state definitions using TypedDict."""

from typing import Annotated, Literal, TypedDict
from langgraph.graph.message import add_messages


class ReviewState(TypedDict):
    """State schema for the PR review LangGraph workflow."""
    
    # PR Metadata
    repo_owner: str
    repo_name: str
    pr_number: int
    pr_title: str
    pr_body: str | None
    
    # Diff Data
    diff_content: str
    files_changed: list[str]
    chunks: list[dict]  # List of diff chunks for large PRs
    current_chunk_index: int
    
    # Review Process
    review_findings: list[dict]  # Accumulated findings from all chunks
    current_analysis: str | None  # Analysis result from current step
    llm_provider_used: str | None
    
    # Flow Control
    has_more_chunks: bool
    retry_count: int
    error_message: str | None
    
    # Output
    final_review_comment: str | None
    status: Literal["pending", "processing", "completed", "failed"]
