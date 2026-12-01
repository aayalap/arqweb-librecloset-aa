
import time
import uuid

import bcrypt
import jwt

from app.config import (
    JWT_SECRET,
    JWT_ALGORITHM,
    JWT_TTL_SECONDS,
)


def hash_secret(secret: str) -> str:
    return bcrypt.hashpw(
        secret.encode("utf-8"),
        bcrypt.gensalt()
    ).decode("utf-8")


def verify_secret(secret: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(
            secret.encode("utf-8"),
            hashed.encode("utf-8")
        )
    except (ValueError, TypeError):
        return False


def create_token(client_id: str, scopes: list[str]) -> str:
    now = int(time.time())

    payload = {
        "sub": client_id,
        "scope": " ".join(scopes),
        "iat": now,
        "exp": now + JWT_TTL_SECONDS,
        "jti": str(uuid.uuid4())
    }

    return jwt.encode(
        payload,
        JWT_SECRET,
        algorithm=JWT_ALGORITHM
    )


def decode_token(token: str) -> dict:
    return jwt.decode(
        token,
        JWT_SECRET,
        algorithms=[JWT_ALGORITHM],
        options={
            "require": [
                "sub",
                "scope",
                "iat",
                "exp",
                "jti"
            ]
        }
    )
