import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from jose import JWTError, jwt
from passlib.context import CryptContext
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization

from app.core.config import settings

password_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Global variables to cache keys loaded from disk
_private_key_pem: str | None = None
_public_key_pem: str | None = None


def get_rsa_keys() -> tuple[str, str]:
    """Load or generate the RS256 RSA keypair for token signing and verification."""
    global _private_key_pem, _public_key_pem
    if _private_key_pem is not None and _public_key_pem is not None:
        return _private_key_pem, _public_key_pem

    priv_path = settings.jwt_private_key_path
    pub_path = settings.jwt_public_key_path

    if settings.app_env == "production":
        if not priv_path or not pub_path:
            raise RuntimeError("CRITICAL: Production JWT key paths must be configured.")
        if not os.path.exists(priv_path) or not os.path.exists(pub_path):
            raise RuntimeError(f"CRITICAL: Production JWT keys not found at: {priv_path} or {pub_path}")
        with open(priv_path, "r", encoding="utf-8") as f:
            _private_key_pem = f.read()
        with open(pub_path, "r", encoding="utf-8") as f:
            _public_key_pem = f.read()
    else:
        # Development / Local / Test environment: automatically generate if not specified or missing
        if not priv_path or not pub_path:
            temp_dir = Path(".tmp")
            temp_dir.mkdir(exist_ok=True)
            priv_path = str(temp_dir / "private_key.pem")
            pub_path = str(temp_dir / "public_key.pem")

        if not os.path.exists(priv_path) or not os.path.exists(pub_path):
            # Generate new 2048-bit RSA keypair
            private_key = rsa.generate_private_key(
                public_exponent=65537,
                key_size=2048
            )
            # Serialize private key
            pem_private = private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.NoEncryption()
            ).decode("utf-8")
            # Serialize public key
            public_key = private_key.public_key()
            pem_public = public_key.public_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PublicFormat.SubjectPublicKeyInfo
            ).decode("utf-8")

            with open(priv_path, "w", encoding="utf-8") as f:
                f.write(pem_private)
            with open(pub_path, "w", encoding="utf-8") as f:
                f.write(pem_public)

            _private_key_pem = pem_private
            _public_key_pem = pem_public
        else:
            with open(priv_path, "r", encoding="utf-8") as f:
                _private_key_pem = f.read()
            with open(pub_path, "r", encoding="utf-8") as f:
                _public_key_pem = f.read()

    return _private_key_pem, _public_key_pem


def hash_password(password: str) -> str:
    return password_context.hash(password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    return password_context.verify(plain_password, password_hash)


def create_token(subject: str, expires_delta: timedelta, extra_claims: dict[str, Any] | None = None) -> tuple[str, str]:
    """Create a JWT token signed with RS256 with automatic jti generation.
    
    Returns a tuple of (encoded_token, jti).
    """
    now = datetime.now(timezone.utc)
    jti = str(uuid4())
    payload: dict[str, Any] = {
        "sub": subject,
        "iat": int(now.timestamp()),
        "exp": int((now + expires_delta).timestamp()),
        "jti": jti,
    }
    if extra_claims:
        payload.update(extra_claims)

    priv_key, _ = get_rsa_keys()
    encoded = jwt.encode(payload, priv_key, algorithm="RS256")
    return encoded, jti


def create_access_token(subject: str, expires_delta: timedelta | None = None) -> str:
    if expires_delta is None:
        expires_delta = timedelta(minutes=settings.access_token_expire_minutes)
    token, _ = create_token(subject, expires_delta)
    return token


def create_refresh_token(subject: str, expires_delta: timedelta | None = None) -> str:
    if expires_delta is None:
        expires_delta = timedelta(minutes=settings.refresh_token_expire_minutes)
    token, _ = create_token(subject, expires_delta, extra_claims={"scope": "refresh"})
    return token


def decode_token(token: str) -> dict[str, Any]:
    _, pub_key = get_rsa_keys()
    try:
        payload = jwt.decode(token, pub_key, algorithms=["RS256"])
    except JWTError as exc:
        raise ValueError("Invalid authentication token.") from exc
    return payload
