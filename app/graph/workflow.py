"""LangGraph workflow compilation for the PR review agent."""

import logging
from langgraph.graph import StateGraph, END

from app.graph.state import ReviewState
from app.graph.nodes import (
    fetch_diff_node,
    chunk_diff_node,
    analyze_chunk_node,
    check_chunks_node,
    compile_review_node,
    post_review_node,
)
from app.graph.edges import should_continue_analysis

logger = logging.getLogger(__name__)


def create_review_workflow() -> StateGraph:
    """
    Create and compile the LangGraph workflow for PR reviews.
    
    Workflow:
    1. Fetch diff from GitHub via MCP
    2. Chunk diff if large
    3. Loop: Analyze each chunk with LLM
    4. Compile all findings
    5. Post review to GitHub
    
    Returns:
        Compiled StateGraph ready for execution.
    """
    
    # Initialize the graph with our state schema
    workflow = StateGraph(ReviewState)
    
    # Add all nodes
    workflow.add_node("fetch_diff", fetch_diff_node)
    workflow.add_node("chunk_diff", chunk_diff_node)
    workflow.add_node("analyze_chunk", analyze_chunk_node)
    workflow.add_node("check_chunks", check_chunks_node)
    workflow.add_node("compile_review", compile_review_node)
    workflow.add_node("post_review", post_review_node)
    
    # Set entry point
    workflow.set_entry_point("fetch_diff")
    
    # Define edges
    workflow.add_edge("fetch_diff", "chunk_diff")
    workflow.add_edge("chunk_diff", "analyze_chunk")
    workflow.add_edge("analyze_chunk", "check_chunks")
    
    # Conditional edge after checking chunks
    workflow.add_conditional_edges(
        "check_chunks",
        should_continue_analysis,
        {
            "analyze": "analyze_chunk",  # Loop back to analyze next chunk
            "compile": "compile_review",  # Move to compilation
            "end": END  # End on failure
        }
    )
    
    # Continue to posting after compilation
    workflow.add_edge("compile_review", "post_review")
    
    # End after posting
    workflow.add_edge("post_review", END)
    
    # Compile the graph
    compiled_graph = workflow.compile()
    logger.info("LangGraph workflow compiled successfully")
    
    return compiled_graph


# Global workflow instance
review_workflow = create_review_workflow()
