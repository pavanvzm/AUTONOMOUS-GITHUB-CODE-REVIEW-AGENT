"""Security utilities for HMAC validation and GitHub App JWT generation."""

import hashlib
import hmac
import time
from datetime import datetime, timedelta

import jwt
from cryptography.hazmat.primitives import serialization
from fastapi import HTTPException, status

from app.config import settings


def verify_github_webhook_signature(payload: bytes, signature: str) -> bool:
    """
    Verify the HMAC SHA256 signature of a GitHub webhook.
    
    Args:
        payload: The raw request body bytes.
        signature: The signature from the X-Hub-Signature-256 header.
        
    Returns:
        True if the signature is valid, False otherwise.
    """
    secret = settings.github_webhook_secret.encode("utf-8")
    
    # GitHub sends signature as "sha256=<hex>"
    if not signature.startswith("sha256="):
        return False
    
    provided_hash = signature.split("=")[1]
    
    # Calculate expected hash
    expected_hash = hmac.new(secret, payload, hashlib.sha256).hexdigest()
    
    return hmac.compare_digest(expected_hash, provided_hash)


def generate_github_app_jwt() -> str:
    """
    Generate a JWT for GitHub App authentication.
    
    Returns:
        A signed JWT string.
    """
    now = int(time.time())
    payload = {
        "iat": now,  # Issued at time
        "exp": now + (10 * 60),  # Expires in 10 minutes
        "iss": settings.github_app_id,  # Issuer (App ID)
    }
    
    private_key = settings.github_private_key
    pem_key = serialization.load_pem_private_key(
        private_key.encode("utf-8"), password=None
    )
    
    token = jwt.encode(payload, pem_key, algorithm="RS256")
    return token


def validate_webhook_request(headers: dict, body: bytes) -> None:
    """
    Validate a GitHub webhook request.
    
    Args:
        headers: Request headers dictionary.
        body: Raw request body bytes.
        
    Raises:
        HTTPException: If validation fails.
    """
    signature = headers.get("X-Hub-Signature-256")
    if not signature:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing X-Hub-Signature-256 header",
        )
    
    if not verify_github_webhook_signature(body, signature):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid webhook signature",
        )
