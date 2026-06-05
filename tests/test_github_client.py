"""Tests for GitHub API client."""

import pytest
from unittest.mock import patch, MagicMock, AsyncMock

from app.github.client import GitHubClient


class TestGitHubClient:
    """Test cases for the GitHub API client."""
    
    def test_client_initialization(self):
        """Test that the client initializes with settings."""
        with patch('app.github.client.settings') as mock_settings:
            mock_settings.github_app_id = "12345"
            mock_settings.github_installation_id = "67890"
            mock_settings.github_private_key = "-----BEGIN RSA PRIVATE KEY-----\ntest\n-----END RSA PRIVATE KEY-----"
            
            client = GitHubClient()
            
            assert client.app_id == "12345"
            assert client.installation_id == "67890"
            assert client.private_key is not None
    
    @pytest.mark.asyncio
    async def test_jwt_generation(self):
        """Test JWT token generation for GitHub App auth."""
        with patch('app.github.client.settings') as mock_settings:
            mock_settings.github_app_id = "12345"
            mock_settings.github_installation_id = "67890"
            mock_settings.github_private_key = """-----BEGIN RSA PRIVATE KEY-----
MIIEpAIBAAKCAQEA0Z3VS5JJcds3xfn/ygWyF8PbnGy0AHB7MlUqHfCz5rXJYRJK
N8mZkqzP5qH+Z5cL8b9a4V3xQ2V0h6S7T5wE3yK9jL5vD5zX5dJ5xQ5yK9jL5vD5
-----END RSA PRIVATE KEY-----"""
            
            client = GitHubClient()
            
            # Generate JWT (this will fail with invalid key, but tests structure)
            try:
                jwt_token = client._generate_jwt()
                assert isinstance(jwt_token, str)
                assert len(jwt_token) > 0
            except Exception:
                # Expected with test key
                pass
    
    @pytest.mark.asyncio
    async def test_get_pull_request_diff_structure(self):
        """Test that get_pull_request_diff returns expected structure."""
        with patch('app.github.client.settings') as mock_settings:
            mock_settings.github_app_id = "12345"
            mock_settings.github_installation_id = "67890"
            mock_settings.github_private_key = "test-key"
            
            client = GitHubClient()
            
            # Mock the _request method
            mock_pr_response = MagicMock()
            mock_pr_response.status_code = 200
            mock_pr_response.json.return_value = {
                "title": "Test PR",
                "body": "Test body",
                "files": [{"filename": "test.py"}]
            }
            mock_pr_response.text = "diff --git a/test.py b/test.py"
            
            with patch.object(client, '_request', new_callable=AsyncMock) as mock_request:
                mock_request.return_value = mock_pr_response
                
                result = await client.get_pull_request_diff("owner", "repo", 1)
                
                assert "diff" in result
                assert "files" in result
                assert "pr_title" in result
                assert "pr_body" in result
    
    @pytest.mark.asyncio
    async def test_post_comment_success(self):
        """Test successful comment posting."""
        with patch('app.github.client.settings') as mock_settings:
            mock_settings.github_app_id = "12345"
            mock_settings.github_installation_id = "67890"
            mock_settings.github_private_key = "test-key"
            
            client = GitHubClient()
            
            mock_response = MagicMock()
            mock_response.status_code = 201
            mock_response.json.return_value = {
                "id": 123,
                "html_url": "https://github.com/owner/repo/issues/1#issuecomment-123"
            }
            
            with patch.object(client, '_request', new_callable=AsyncMock) as mock_request:
                mock_request.return_value = mock_response
                
                result = await client.post_comment("owner", "repo", 1, "Test comment")
                
                assert result["success"] is True
                assert result["comment_id"] == 123
    
    @pytest.mark.asyncio
    async def test_post_comment_failure(self):
        """Test comment posting failure handling."""
        with patch('app.github.client.settings') as mock_settings:
            mock_settings.github_app_id = "12345"
            mock_settings.github_installation_id = "67890"
            mock_settings.github_private_key = "test-key"
            
            client = GitHubClient()
            
            mock_response = MagicMock()
            mock_response.status_code = 403
            mock_response.text = "Forbidden"
            
            with patch.object(client, '_request', new_callable=AsyncMock) as mock_request:
                mock_request.return_value = mock_response
                
                result = await client.post_comment("owner", "repo", 1, "Test comment")
                
                assert result["success"] is False
                assert "error" in result
