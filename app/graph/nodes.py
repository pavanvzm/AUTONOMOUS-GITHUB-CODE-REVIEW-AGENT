"""LangGraph node functions for the PR review workflow."""

import logging
from typing import Any

from app.config import settings
from app.graph.state import ReviewState
from app.llm.router import get_llm_router
from app.mcp.tools import get_pr_diff_tool, post_pr_review_tool

logger = logging.getLogger(__name__)


async def fetch_diff_node(state: ReviewState) -> ReviewState:
    """
    Fetch the PR diff using the MCP tool.
    
    This node calls the MCP server to retrieve the full diff for the PR.
    """
    logger.info(f"Fetching diff for PR #{state['pr_number']} in {state['repo_owner']}/{state['repo_name']}")
    
    try:
        # Call MCP tool to get diff
        diff_result = await get_pr_diff_tool(
            owner=state["repo_owner"],
            repo=state["repo_name"],
            pr_number=state["pr_number"]
        )
        
        state["diff_content"] = diff_result.get("diff", "")
        state["files_changed"] = diff_result.get("files", [])
        state["status"] = "processing"
        
        logger.info(f"Fetched diff with {len(state['files_changed'])} files changed")
        
    except Exception as e:
        logger.error(f"Failed to fetch diff: {e}")
        state["error_message"] = str(e)
        state["status"] = "failed"
    
    return state


async def chunk_diff_node(state: ReviewState) -> ReviewState:
    """
    Chunk the diff if it exceeds context window limits.
    
    This node splits large diffs into manageable chunks for iterative processing.
    """
    diff_content = state["diff_content"]
    
    # Simple chunking strategy: split by file
    # In production, you might want more sophisticated chunking based on token count
    if len(diff_content) > 50000:  # Approximate threshold
        logger.info("Diff is large, chunking by file...")
        chunks = []
        current_chunk = ""
        current_files = []
        
        lines = diff_content.split('\n')
        for line in lines:
            if line.startswith('diff --git'):
                if current_chunk:
                    chunks.append({
                        "content": current_chunk,
                        "files": current_files.copy()
                    })
                    current_chunk = ""
                    current_files = []
            current_chunk += line + '\n'
            if line.startswith('+++ b/'):
                filename = line.replace('+++ b/', '').strip()
                current_files.append(filename)
        
        if current_chunk:
            chunks.append({
                "content": current_chunk,
                "files": current_files
            })
        
        state["chunks"] = chunks
        state["current_chunk_index"] = 0
        state["has_more_chunks"] = len(chunks) > 0
        logger.info(f"Split diff into {len(chunks)} chunks")
    else:
        # No chunking needed
        state["chunks"] = [{"content": diff_content, "files": state["files_changed"]}]
        state["current_chunk_index"] = 0
        state["has_more_chunks"] = False
    
    return state


async def analyze_chunk_node(state: ReviewState) -> ReviewState:
    """
    Analyze the current diff chunk using an LLM.
    
    This node uses the multi-LLM router to analyze code for security, quality, performance, and style.
    """
    chunk_index = state["current_chunk_index"]
    if chunk_index >= len(state["chunks"]):
        logger.warning("No more chunks to analyze")
        return state
    
    current_chunk = state["chunks"][chunk_index]
    chunk_content = current_chunk["content"]
    
    logger.info(f"Analyzing chunk {chunk_index + 1}/{len(state['chunks'])}")
    
    try:
        # Get LLM router with fallback
        router = get_llm_router()
        
        # Comprehensive review prompt
        prompt = f"""You are an expert code reviewer analyzing a pull request diff.
Review the following code changes for:
1. Security vulnerabilities
2. Bugs and logical errors
3. Code quality and best practices
4. Performance issues
5. Style and readability

Provide specific, actionable feedback with line numbers where applicable.

PR Title: {state['pr_title']}
{f'PR Body: {state["pr_body"]}' if state['pr_body'] else ''}

--- DIFF START ---
{chunk_content}
--- DIFF END ---

Format your response as a structured review with clear sections."""

        # Get analysis from LLM with fallback
        analysis = await router.invoke(prompt)
        
        state["current_analysis"] = analysis
        state["review_findings"].append({
            "chunk_index": chunk_index,
            "files": current_chunk.get("files", []),
            "analysis": analysis
        })
        state["llm_provider_used"] = router.current_provider
        
        logger.info(f"Analysis complete using {router.current_provider}")
        
    except Exception as e:
        logger.error(f"LLM analysis failed: {e}")
        state["error_message"] = f"LLM analysis failed: {str(e)}"
        state["retry_count"] = state.get("retry_count", 0) + 1
        
        if state["retry_count"] >= 3:
            state["status"] = "failed"
    
    return state


async def check_chunks_node(state: ReviewState) -> ReviewState:
    """
    Check if there are more chunks to process.
    
    This edge function determines whether to continue looping or finish.
    """
    state["current_chunk_index"] = state.get("current_chunk_index", 0) + 1
    state["has_more_chunks"] = state["current_chunk_index"] < len(state["chunks"])
    
    if state["has_more_chunks"]:
        logger.info(f"More chunks available, continuing to chunk {state['current_chunk_index'] + 1}")
    else:
        logger.info("All chunks processed")
    
    return state


async def compile_review_node(state: ReviewState) -> ReviewState:
    """
    Compile all findings into a final review comment.
    
    This node aggregates analyses from all chunks and formats them for posting.
    """
    findings = state.get("review_findings", [])
    
    if not findings:
        state["final_review_comment"] = "No code changes found to review."
        state["status"] = "completed"
        return state
    
    # Compile findings
    review_parts = [
        "## 🤖 Automated Code Review\n",
        f"**PR:** #{state['pr_number']} - {state['pr_title']}\n",
        f"**Files Changed:** {', '.join(state['files_changed'][:10])}" + 
        ("..." if len(state['files_changed']) > 10 else "") + "\n\n",
        "---\n\n"
    ]
    
    for i, finding in enumerate(findings):
        if i > 0:
            review_parts.append("\n---\n\n")
        review_parts.append(f"### Analysis {i+1}\n")
        review_parts.append(finding["analysis"])
        review_parts.append("\n")
    
    review_parts.append("\n---\n\n*This review was generated autonomously by Reviewer Agent.*")
    
    state["final_review_comment"] = "".join(review_parts)
    state["status"] = "completed"
    
    logger.info("Final review comment compiled")
    return state


async def post_review_node(state: ReviewState) -> ReviewState:
    """
    Post the review comment to GitHub using the MCP tool.
    
    This node calls the MCP server to post the compiled review as a PR comment.
    """
    if not state.get("final_review_comment"):
        logger.warning("No review comment to post")
        return state
    
    logger.info(f"Posting review comment to PR #{state['pr_number']}")
    
    try:
        result = await post_pr_review_tool(
            owner=state["repo_owner"],
            repo=state["repo_name"],
            pr_number=state["pr_number"],
            body=state["final_review_comment"]
        )
        
        if result.get("success"):
            logger.info("Review comment posted successfully")
        else:
            logger.warning(f"Failed to post review: {result.get('error')}")
            state["error_message"] = result.get("error")
            
    except Exception as e:
        logger.error(f"Error posting review: {e}")
        state["error_message"] = str(e)
        state["status"] = "failed"
    
    return state
