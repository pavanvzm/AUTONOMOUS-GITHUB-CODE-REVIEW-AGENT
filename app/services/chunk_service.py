"""Diff chunking service for large PRs."""

import logging
from typing import Any

logger = logging.getLogger(__name__)


class ChunkService:
    """Service for chunking large diffs into manageable pieces."""
    
    # Approximate character limit per chunk (adjust based on LLM context)
    DEFAULT_CHUNK_SIZE = 40000  # ~10k tokens
    OVERLAP_SIZE = 1000  # Overlap between chunks for context
    
    def chunk_by_size(self, diff_content: str, max_size: int = None) -> list[dict[str, Any]]:
        """
        Chunk a diff by character size.
        
        Args:
            diff_content: The full diff content.
            max_size: Maximum characters per chunk.
            
        Returns:
            List of chunk dictionaries with content and metadata.
        """
        max_size = max_size or self.DEFAULT_CHUNK_SIZE
        
        if len(diff_content) <= max_size:
            return [{"content": diff_content, "chunk_index": 0, "total_chunks": 1}]
        
        logger.info(f"Chunking diff ({len(diff_content)} chars) into {max_size} char chunks")
        
        chunks = []
        start = 0
        chunk_index = 0
        
        while start < len(diff_content):
            end = min(start + max_size, len(diff_content))
            
            # Try to find a good breaking point (diff header)
            if end < len(diff_content):
                # Look for the next "diff --git" line
                next_diff = diff_content.find("diff --git", end - self.OVERLAP_SIZE, end)
                if next_diff > start:
                    end = next_diff
            
            chunk_content = diff_content[start:end]
            
            # Extract file names from this chunk
            files = self._extract_files_from_chunk(chunk_content)
            
            chunks.append({
                "content": chunk_content,
                "chunk_index": chunk_index,
                "files": files
            })
            
            start = end
            chunk_index += 1
        
        # Update total chunks in each chunk
        total = len(chunks)
        for chunk in chunks:
            chunk["total_chunks"] = total
        
        logger.info(f"Created {total} chunks")
        return chunks
    
    def chunk_by_file(self, diff_content: str) -> list[dict[str, Any]]:
        """
        Chunk a diff by individual file changes.
        
        Args:
            diff_content: The full diff content.
            
        Returns:
            List of chunk dictionaries, one per file.
        """
        lines = diff_content.split('\n')
        chunks = []
        current_chunk_lines = []
        current_files = []
        
        for line in lines:
            if line.startswith('diff --git'):
                # Save previous chunk if exists
                if current_chunk_lines:
                    chunks.append({
                        "content": '\n'.join(current_chunk_lines),
                        "files": current_files.copy(),
                        "chunk_index": len(chunks)
                    })
                    current_chunk_lines = []
                    current_files = []
            
            current_chunk_lines.append(line)
            
            if line.startswith('+++ b/'):
                filename = line.replace('+++ b/', '').strip()
                current_files.append(filename)
        
        # Don't forget the last chunk
        if current_chunk_lines:
            chunks.append({
                "content": '\n'.join(current_chunk_lines),
                "files": current_files,
                "chunk_index": len(chunks)
            })
        
        # Add total count
        total = len(chunks)
        for i, chunk in enumerate(chunks):
            chunk["total_chunks"] = total
        
        logger.info(f"Split diff into {total} file-based chunks")
        return chunks
    
    def _extract_files_from_chunk(self, chunk_content: str) -> list[str]:
        """Extract file names from a diff chunk."""
        files = []
        for line in chunk_content.split('\n'):
            if line.startswith('+++ b/'):
                filename = line.replace('+++ b/', '').strip()
                files.append(filename)
        return files
    
    def should_chunk(self, diff_content: str) -> bool:
        """Determine if a diff needs chunking."""
        return len(diff_content) > self.DEFAULT_CHUNK_SIZE


# Global service instance
chunk_service = ChunkService()
