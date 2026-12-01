import time

from uuid import UUID
from pydantic import BaseModel
from app.storage import revoke_token
from contextlib import asynccontextmanager
from fastapi import FastAPI, Form, Header
from fastapi.responses import JSONResponse
from jwt import InvalidTokenError
from app.config import JWT_TTL_SECONDS
from app.security import verify_secret, create_token, decode_token
from app.storage import init_db, get_client, connect, is_revoked
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
from fastapi.responses import Response
from app.observability import ( record_decision, record_issued_token)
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
        record_decision(
            result="error",
            client_id=client_id,
            operation="issue_token"
        )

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
        record_decision(
            result="invalid_client",
            client_id=client_id,
            operation="issue_token"
        )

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

    claims = decode_token(token)

    record_issued_token(
        client_id=client_id,
        jti=claims["jti"]
    )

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

def unauthorized():
    return JSONResponse(
        status_code=401,
        headers={
            "WWW-Authenticate": "Bearer"
        },
        content={
            "error": "invalid_token",
            "detail": "Token ausente, invalido, expirado o revocado"
        }
    )

@app.get("/internal/validate")
def validate_token(
    authorization: str | None = Header(default=None),
    x_required_scope: str | None = Header(default=None)
):
    if not authorization:
        record_decision(result="invalid_token")
        return unauthorized()

    parts = authorization.split()

    if len(parts) != 2 or parts[0].lower() != "bearer":
        record_decision(result="invalid_token")
        return unauthorized()

    token = parts[1]

    try:
        claims = decode_token(token)

    except InvalidTokenError:
        record_decision(result="invalid_token")
        return unauthorized()

    client_id = claims["sub"]
    jti = claims["jti"]

    try:
        revoked = is_revoked(jti)

    except Exception:
        record_decision(
            result="error",
            client_id=client_id,
            jti=jti
        )

        return JSONResponse(
            status_code=503,
            content={
                "error": "service_unavailable"
            }
        )

    if revoked:
        record_decision(
            result="revoked",
            client_id=client_id,
            jti=jti
        )

        return unauthorized()

    scopes = claims["scope"].split()

    if x_required_scope and x_required_scope not in scopes:
        record_decision(
            result="insufficient_scope",
            client_id=client_id,
            jti=jti
        )

        return JSONResponse(
            status_code=403,
            content={
                "error": "insufficient_scope",
                "detail": "El cliente no tiene el permiso requerido"
            }
        )

    record_decision(
        result="success",
        client_id=client_id,
        jti=jti
    )

    return JSONResponse(
        status_code=200,
        content={
            "status": "authorized"
        },
        headers={
            "X-Client-ID": client_id,
            "X-Token-JTI": jti
        }
    )

class RevokeRequest(BaseModel):
    jti: UUID

@app.post("/v2/auth/revoke")
def revoke(
    request: RevokeRequest,
    authorization: str | None = Header(default=None)
):
    validation = validate_token(
        authorization=authorization,
        x_required_scope="auth:revoke"
    )

    if validation.status_code != 200:
        return validation

    jti = str(request.jti)

    try:
        revoke_token(
            jti,
            int(time.time()) + JWT_TTL_SECONDS
        )

    except Exception:
        record_decision(
            result="error",
            client_id=validation.headers["X-Client-ID"],
            jti=jti,
            operation="revoke"
        )

        return JSONResponse(
            status_code=503,
            content={
                "error": "service_unavailable"
            }
        )

    record_decision(
        result="success",
        client_id=validation.headers["X-Client-ID"],
        jti=jti,
        operation="revoke"
    )

    return JSONResponse(
        status_code=200,
        content={
            "status": "revoked",
            "jti": jti
        }
    )

@app.get("/metrics")
def metrics():
    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST
    )