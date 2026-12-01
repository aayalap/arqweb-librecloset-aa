
import os

SERVICE_NAME = "auth-svc"

JWT_SECRET = os.environ["JWT_SECRET"]
JWT_ALGORITHM = "HS256"
JWT_TTL_SECONDS = 900

DATABASE_PATH = os.getenv(
    "AUTH_DATABASE_PATH",
    "/data/auth.db"
)

if len(JWT_SECRET.encode("utf-8")) < 32:
    raise RuntimeError(
        "JWT_SECRET debe tener al menos 32 bytes"
    )
