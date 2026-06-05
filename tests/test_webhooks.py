"""Tests for webhook HMAC validation."""

import pytest
import hmac
import hashlib
from fastapi import HTTPException

from app.security import verify_github_webhook_signature, validate_webhook_request


class TestWebhookValidation:
    """Test cases for GitHub webhook signature validation."""
    
    def test_valid_signature(self):
        """Test that a valid signature passes validation."""
        payload = b'{"action": "opened", "pull_request": {"number": 1}}'
        secret = "test_secret"
        
        # Generate valid signature
        expected_hash = hmac.new(
            secret.encode("utf-8"),
            payload,
            hashlib.sha256
        ).hexdigest()
        
        signature = f"sha256={expected_hash}"
        
        # Temporarily set the secret
        import os
        old_secret = os.environ.get("GITHUB_WEBHOOK_SECRET")
        os.environ["GITHUB_WEBHOOK_SECRET"] = secret
        
        # Reload settings to pick up new env var
        from app.config import settings
        settings.github_webhook_secret = secret
        
        result = verify_github_webhook_signature(payload, signature)
        assert result is True
        
        # Restore
        if old_secret:
            os.environ["GITHUB_WEBHOOK_SECRET"] = old_secret
    
    def test_invalid_signature(self):
        """Test that an invalid signature fails validation."""
        payload = b'{"action": "opened"}'
        signature = "sha256=invalidhash123"
        
        import os
        old_secret = os.environ.get("GITHUB_WEBHOOK_SECRET")
        os.environ["GITHUB_WEBHOOK_SECRET"] = "test_secret"
        
        from app.config import settings
        settings.github_webhook_secret = "test_secret"
        
        result = verify_github_webhook_signature(payload, signature)
        assert result is False
        
        if old_secret:
            os.environ["GITHUB_WEBHOOK_SECRET"] = old_secret
    
    def test_missing_signature_header(self):
        """Test that missing signature header raises exception."""
        headers = {}
        body = b'{}'
        
        with pytest.raises(HTTPException) as exc_info:
            validate_webhook_request(headers, body)
        
        assert exc_info.value.status_code == 400
        assert "Missing X-Hub-Signature-256" in exc_info.value.detail
    
    def test_invalid_signature_raises_exception(self):
        """Test that invalid signature raises 401 exception."""
        headers = {"X-Hub-Signature-256": "sha256=invalid"}
        body = b'{}'
        
        import os
        os.environ["GITHUB_WEBHOOK_SECRET"] = "test_secret"
        
        from app.config import settings
        settings.github_webhook_secret = "test_secret"
        
        with pytest.raises(HTTPException) as exc_info:
            validate_webhook_request(headers, body)
        
        assert exc_info.value.status_code == 401
        assert "Invalid webhook signature" in exc_info.value.detail
