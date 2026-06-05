"""GitHub utility functions."""

import logging
from typing import Any

logger = logging.getLogger(__name__)


def calculate_diff_size(diff_content: str) -> int:
    """
    Calculate the approximate size of a diff.
    
    Args:
        diff_content: The git diff content string.
        
    Returns:
        Number of characters in the diff.
    """
    return len(diff_content)


def estimate_tokens(text: str) -> int:
    """
    Estimate the number of tokens in a text string.
    
    Rough approximation: 1 token ≈ 4 characters for English text.
    
    Args:
        text: Input text string.
        
    Returns:
        Estimated token count.
    """
    return len(text) // 4


def should_chunk_diff(diff_content: str, max_tokens: int = 50000) -> bool:
    """
    Determine if a diff should be chunked based on token estimate.
    
    Args:
        diff_content: The git diff content.
        max_tokens: Maximum token threshold before chunking.
        
    Returns:
        True if chunking is recommended, False otherwise.
    """
    estimated = estimate_tokens(diff_content)
    return estimated > max_tokens


def format_file_list(files: list[str], max_files: int = 10) -> str:
    """
    Format a list of changed files for display.
    
    Args:
        files: List of file paths.
        max_files: Maximum number of files to show before truncating.
        
    Returns:
        Formatted string representation.
    """
    if len(files) <= max_files:
        return ", ".join(files)
    
    shown = files[:max_files]
    remaining = len(files) - max_files
    return ", ".join(shown) + f"... and {remaining} more"
