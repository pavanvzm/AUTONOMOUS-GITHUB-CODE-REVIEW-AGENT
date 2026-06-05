"""LangGraph edge functions for conditional routing."""

from app.graph.state import ReviewState


def should_continue_analysis(state: ReviewState) -> str:
    """
    Determine whether to continue analyzing chunks or move to compilation.
    
    Returns:
        "analyze" if there are more chunks to process
        "compile" if all chunks have been processed
    """
    if state.get("status") == "failed":
        return "end"
    
    if state.get("has_more_chunks", False):
        return "analyze"
    
    return "compile"


def should_retry_or_fail(state: ReviewState) -> str:
    """
    Determine whether to retry on error or fail the workflow.
    
    Returns:
        "retry" if retry count is below threshold
        "fail" if max retries exceeded
    """
    if state.get("status") == "failed":
        return "end"
    
    retry_count = state.get("retry_count", 0)
    if retry_count >= 3:
        return "fail"
    
    return "retry"
