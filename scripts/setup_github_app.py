#!/usr/bin/env python3
"""
Helper script to generate GitHub App credentials.

This script helps you:
1. Generate a private key pair (if you don't want to use GitHub's generated one)
2. Validate your .pem file format
3. Test JWT generation with your credentials
"""

import os
import sys
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import hashes


def generate_private_key(output_path: str = "github_app_private_key.pem"):
    """Generate a new RSA private key for GitHub App."""
    print("Generating new RSA private key...")
    
    key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048,
        backend=default_backend()
    )
    
    pem = key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.TraditionalOpenSSL,
        encryption_algorithm=serialization.NoEncryption()
    )
    
    with open(output_path, "wb") as f:
        f.write(pem)
    
    print(f"Private key saved to: {os.path.abspath(output_path)}")
    print("\n⚠️  IMPORTANT: Upload this key to your GitHub App settings!")
    print("   Go to: GitHub Settings > Developer Settings > GitHub Apps > [Your App]")
    print("   Then download the private key or use this generated one.")
    
    return output_path


def validate_pem_file(pem_path: str):
    """Validate that a PEM file is properly formatted."""
    print(f"Validating PEM file: {pem_path}")
    
    if not os.path.exists(pem_path):
        print(f"❌ Error: File not found at {pem_path}")
        return False
    
    try:
        with open(pem_path, "rb") as f:
            pem_data = f.read()
        
        # Try to load the key
        key = serialization.load_pem_private_key(
            pem_data,
            password=None,
            backend=default_backend()
        )
        
        print("✅ PEM file is valid!")
        print(f"   Key type: {type(key).__name__}")
        print(f"   Key size: {key.key_size} bits")
        return True
        
    except Exception as e:
        print(f"❌ Invalid PEM file: {e}")
        return False


def test_jwt_generation(app_id: str, pem_path: str):
    """Test JWT generation with provided credentials."""
    print(f"\nTesting JWT generation for App ID: {app_id}")
    
    try:
        import jwt
        import time
        
        with open(pem_path, "rb") as f:
            pem_data = f.read()
        
        now = int(time.time())
        payload = {
            "iat": now,
            "exp": now + (10 * 60),
            "iss": app_id
        }
        
        token = jwt.encode(payload, pem_data, algorithm="RS256")
        
        print("✅ JWT generated successfully!")
        print(f"   Token (first 50 chars): {token[:50]}...")
        return True
        
    except Exception as e:
        print(f"❌ JWT generation failed: {e}")
        return False


def main():
    """Main entry point."""
    print("=" * 60)
    print("GitHub App Credentials Helper")
    print("=" * 60)
    print()
    
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python scripts/setup_github_app.py generate  - Generate new private key")
        print("  python scripts/setup_github_app.py validate <path>  - Validate PEM file")
        print("  python scripts/setup_github_app.py test <app_id> <pem_path>  - Test JWT")
        print()
        return
    
    command = sys.argv[1]
    
    if command == "generate":
        generate_private_key()
    
    elif command == "validate":
        if len(sys.argv) < 3:
            print("❌ Error: Please provide PEM file path")
            return
        validate_pem_file(sys.argv[2])
    
    elif command == "test":
        if len(sys.argv) < 4:
            print("❌ Error: Please provide App ID and PEM file path")
            return
        app_id = sys.argv[2]
        pem_path = sys.argv[3]
        
        if validate_pem_file(pem_path):
            test_jwt_generation(app_id, pem_path)
    
    else:
        print(f"❌ Unknown command: {command}")


if __name__ == "__main__":
    main()
