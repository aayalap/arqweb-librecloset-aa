
from contextlib import asynccontextmanager

from fastapi import FastAPI, Form
from fastapi.responses import JSONResponse

from app.config import JWT_TTL_SECONDS
from app.security import verify_secret, create_token
from app.storage import init_db, get_client, connect


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="auth-svc",
    version="1.0.0",
    lifespan=lifespan
)


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.get("/readyz")
def readyz():
    try:
        with connect() as db:
            db.execute("SELECT 1").fetchone()

        return {
            "status": "ready",
            "database": True
        }

    except Exception:
        return JSONResponse(
            status_code=503,
            content={
                "status": "not_ready",
                "database": False
            }
        )


@app.post("/v2/auth/token")
def issue_token(
    client_id: str = Form(...),
    client_secret: str = Form(...),
    grant_type: str = Form("client_credentials")
):
    if grant_type != "client_credentials":
        return JSONResponse(
            status_code=400,
            content={
                "error": "unsupported_grant_type"
            }
        )

    client = get_client(client_id)

    if not client or not verify_secret(
        client_secret,
        client["secret_hash"]
    ):
        return JSONResponse(
            status_code=401,
            headers={
                "WWW-Authenticate": "Bearer"
            },
            content={
                "error": "invalid_client",
                "detail": "Credenciales invalidas"
            }
        )

    scopes = client["scope"].split()

    token = create_token(client_id, scopes)

    return JSONResponse(
        headers={
            "Cache-Control": "no-store",
            "Pragma": "no-cache"
        },
        content={
            "access_token": token,
            "token_type": "Bearer",
            "expires_in": JWT_TTL_SECONDS,
            "scope": client["scope"]
        }
    )
