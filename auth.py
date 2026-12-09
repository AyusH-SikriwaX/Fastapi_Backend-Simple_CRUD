

import os
from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash


# JWT signing algorithm
ALGORITHM = "HS256"

# Token validity
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Initialize Argon2 password hashing
password_hash = PasswordHash.recommended()


def get_secret_key() -> str:
    """Retrieve the JWT secret key from environment variables."""
    secret = os.getenv("SECRET_KEY")

    if not secret:
        raise RuntimeError("SECRET_KEY environment variable is not configured")

    return secret


def hash_password(password: str) -> str:
    """Convert a plain-text password into a secure hash."""
    return password_hash.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a submitted password against its stored hash."""
    return password_hash.verify(plain_password, hashed_password)


def create_access_token(user_id: int) -> str:
    """Generate a signed JWT for an authenticated user."""
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    payload = {
        "sub": str(user_id),
        "exp": expire
    }

    return jwt.encode(
        payload,
        get_secret_key(),
        algorithm=ALGORITHM
    )


def decode_access_token(token: str) -> dict:
    """Verify a JWT and return its payload."""
    return jwt.decode(
        token,
        get_secret_key(),
        algorithms=[ALGORITHM]
    )
