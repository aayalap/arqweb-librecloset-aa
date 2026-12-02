
import base64
import json
import os
import secrets
import sys
import tempfile
import time
import uuid
from pathlib import Path

import jwt
import pytest
from fastapi.testclient import TestClient


# Entorno aislado: no utiliza configuracion de produccion.
TEMP_DIR = tempfile.TemporaryDirectory()

os.environ["JWT_SECRET"] = secrets.token_hex(32)
os.environ["AUTH_DATABASE_PATH"] = str(
    Path(TEMP_DIR.name) / "auth-test.db"
)

SERVICE_DIR = (
    Path(__file__).resolve().parents[3]
    / "cna"
    / "services"
    / "auth-svc"
)

sys.path.insert(0, str(SERVICE_DIR))

from app.main import app
from app.config import JWT_SECRET, JWT_ALGORITHM
from app.security import (
    hash_secret,
    verify_secret,
    create_token,
    decode_token
)
from app.storage import (
    save_client,
    get_client,
    revoke_token,
    is_revoked
)


CLIENT_SECRET = "solo-para-pruebas-locales"

CLIENTS = {
    "cliente-calendar": ["calendar:read"],
    "cliente-consulta": ["stats:read", "weather:read"],
    "cliente-admin": [
        "calendar:read",
        "stats:read",
        "weather:read",
        "auth:revoke"
    ]
}


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        for client_id, scopes in CLIENTS.items():
            save_client(
                client_id,
                hash_secret(CLIENT_SECRET),
                scopes
            )

        yield test_client

    TEMP_DIR.cleanup()


def issue(client, client_id):
    response = client.post(
        "/v2/auth/token",
        data={
            "client_id": client_id,
            "client_secret": CLIENT_SECRET,
            "grant_type": "client_credentials"
        }
    )

    assert response.status_code == 200
    return response.json()["access_token"]


def validate(client, token=None, scope=None):
    headers = {}

    if token is not None:
        headers["Authorization"] = f"Bearer {token}"

    if scope is not None:
        headers["X-Required-Scope"] = scope

    return client.get(
        "/internal/validate",
        headers=headers
    )


def assert_unauthorized(response):
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert response.json()["error"] == "invalid_token"


# R1: almacenamiento seguro y emision de JWT.

def test_r1_bcrypt():
    hashed = hash_secret(CLIENT_SECRET)

    assert hashed != CLIENT_SECRET
    assert hashed.startswith(("$2a$", "$2b$", "$2y$"))
    assert verify_secret(CLIENT_SECRET, hashed)
    assert not verify_secret("incorrecto", hashed)


def test_r1_client_storage(client):
    stored = get_client("cliente-calendar")

    assert stored["secret_hash"] != CLIENT_SECRET
    assert verify_secret(
        CLIENT_SECRET,
        stored["secret_hash"]
    )
    assert stored["scope"] == "calendar:read"


def test_t1_issue_token(client):
    response = client.post(
        "/v2/auth/token",
        data={
            "client_id": "cliente-calendar",
            "client_secret": CLIENT_SECRET,
            "grant_type": "client_credentials"
        }
    )

    assert response.status_code == 200

    body = response.json()

    assert body["token_type"] == "Bearer"
    assert body["expires_in"] == 900
    assert body["scope"] == "calendar:read"
    assert response.headers["Cache-Control"] == "no-store"

    claims = decode_token(body["access_token"])

    assert claims["sub"] == "cliente-calendar"
    assert claims["scope"] == "calendar:read"
    assert claims["exp"] - claims["iat"] == 900
    assert uuid.UUID(claims["jti"])

    assert jwt.get_unverified_header(
        body["access_token"]
    )["alg"] == JWT_ALGORITHM


def test_r1_invalid_client(client):
    response = client.post(
        "/v2/auth/token",
        data={
            "client_id": "cliente-calendar",
            "client_secret": "incorrecto",
            "grant_type": "client_credentials"
        }
    )

    assert response.status_code == 401
    assert response.json()["error"] == "invalid_client"
    assert "access_token" not in response.json()


# R2: validacion de tokens.

def test_t1_missing_token(client):
    assert_unauthorized(validate(client))


def test_t1_valid_token(client):
    token = issue(client, "cliente-calendar")

    response = validate(
        client,
        token,
        "calendar:read"
    )

    assert response.status_code == 200
    assert response.headers["X-Client-ID"] == "cliente-calendar"
    assert response.headers["X-Token-JTI"] == decode_token(token)["jti"]


def test_t2_expired_token(client):
    now = int(time.time())

    claims = {
        "sub": "cliente-calendar",
        "scope": "calendar:read",
        "iat": now - 1000,
        "exp": now - 100,
        "jti": str(uuid.uuid4())
    }

    token = jwt.encode(
        claims,
        JWT_SECRET,
        algorithm=JWT_ALGORITHM
    )

    assert_unauthorized(
        validate(client, token, "calendar:read")
    )


def test_t2_tampered_payload(client):
    token = issue(client, "cliente-calendar")
    header, payload, signature = token.split(".")

    assert validate(
        client, token, "calendar:read"
    ).status_code == 200

    claims = decode_token(token)
    claims["scope"] = "stats:read"

    modified_payload = (
        base64.urlsafe_b64encode(
            json.dumps(claims).encode()
        )
        .decode()
        .rstrip("=")
    )

    modified = (
        f"{header}.{modified_payload}.{signature}"
    )

    assert_unauthorized(
        validate(client, modified, "stats:read")
    )


def test_t2_alg_none(client):
    token = issue(client, "cliente-calendar")
    claims = decode_token(token)

    unsigned = jwt.encode(
        claims,
        key="",
        algorithm="none"
    )

    assert_unauthorized(
        validate(client, unsigned, "calendar:read")
    )


# R3: fallo interno de almacenamiento.
# La caida completa del servicio se prueba en E2E.

def test_r3_storage_unavailable(client, monkeypatch):
    token = issue(client, "cliente-calendar")

    def unavailable(jti):
        raise RuntimeError("Fallo simulado")

    monkeypatch.setattr(
        "app.main.is_revoked",
        unavailable
    )

    response = validate(
        client,
        token,
        "calendar:read"
    )

    assert response.status_code == 503
    assert response.json()["error"] == "service_unavailable"


# R4: scopes y revocacion.

@pytest.mark.parametrize(
    "client_id,scope,expected",
    [
        ("cliente-calendar", "calendar:read", 200),
        ("cliente-calendar", "stats:read", 403),
        ("cliente-calendar", "weather:read", 403),
        ("cliente-consulta", "calendar:read", 403),
        ("cliente-consulta", "stats:read", 200),
        ("cliente-consulta", "weather:read", 200),
        ("cliente-admin", "calendar:read", 200),
        ("cliente-admin", "stats:read", 200),
        ("cliente-admin", "weather:read", 200)
    ]
)
def test_t4_scope_matrix(
    client, client_id, scope, expected
):
    token = issue(client, client_id)

    response = validate(client, token, scope)

    assert response.status_code == expected

    if expected == 403:
        assert response.json()["error"] == "insufficient_scope"


def test_t4_revocation_without_permission(client):
    token = issue(client, "cliente-calendar")
    jti = decode_token(token)["jti"]

    response = client.post(
        "/v2/auth/revoke",
        headers={
            "Authorization": f"Bearer {token}"
        },
        json={"jti": jti}
    )

    assert response.status_code == 403
    assert not is_revoked(jti)


def test_t4_revoke_token(client):
    token = issue(client, "cliente-calendar")
    admin = issue(client, "cliente-admin")

    jti = decode_token(token)["jti"]

    assert validate(
        client, token, "calendar:read"
    ).status_code == 200

    start = time.monotonic()

    response = client.post(
        "/v2/auth/revoke",
        headers={
            "Authorization": f"Bearer {admin}"
        },
        json={"jti": jti}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "revoked"
    assert is_revoked(jti)

    rejected = validate(
        client,
        token,
        "calendar:read"
    )

    elapsed = time.monotonic() - start

    assert_unauthorized(rejected)
    assert elapsed <= 5


# R5: metricas y logs.

def test_r5_metrics_and_logs(client, capsys):
    from app.observability import (
        AUTH_REQUESTS,
        AUTH_TOKENS_ISSUED
    )

    success_before = AUTH_REQUESTS.labels(
        result="success"
    )._value.get()

    invalid_before = AUTH_REQUESTS.labels(
        result="invalid_token"
    )._value.get()

    issued_before = AUTH_TOKENS_ISSUED._value.get()

    capsys.readouterr()

    token = issue(client, "cliente-calendar")

    assert validate(
        client, token, "calendar:read"
    ).status_code == 200

    assert_unauthorized(validate(client))

    assert AUTH_TOKENS_ISSUED._value.get() == issued_before + 1

    assert AUTH_REQUESTS.labels(
        result="success"
    )._value.get() == success_before + 2

    assert AUTH_REQUESTS.labels(
        result="invalid_token"
    )._value.get() == invalid_before + 1

    response = client.get("/metrics")

    assert response.status_code == 200
    assert "auth_requests_total" in response.text
    assert "auth_tokens_issued_total" in response.text

    output = capsys.readouterr().out

    events = [
        json.loads(line)
        for line in output.splitlines()
        if '"event": "auth_decision"' in line
    ]

    assert len(events) == 3

    for event in events:
        assert {"client_id", "jti", "result"}.issubset(event)

    assert token not in output
    assert CLIENT_SECRET not in output


# Pruebas de contrato de respuestas y endpoints.

def test_contract_health(client):
    response = client.get("/healthz")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_contract_readiness(client):
    response = client.get("/readyz")

    assert response.status_code == 200
    assert response.json()["database"] is True


def test_contract_openapi_paths(client):
    schema = client.get("/openapi.json").json()

    assert "post" in schema["paths"]["/v2/auth/token"]
    assert "post" in schema["paths"]["/v2/auth/revoke"]
    assert "get" in schema["paths"]["/internal/validate"]
    assert "get" in schema["paths"]["/metrics"]


def test_contract_unauthorized_json(client):
    response = validate(client)

    assert_unauthorized(response)
    assert response.headers["Content-Type"].startswith(
        "application/json"
    )
    assert "detail" in response.json()


def test_contract_forbidden_json(client):
    token = issue(client, "cliente-calendar")

    response = validate(client, token, "stats:read")

    assert response.status_code == 403
    assert response.headers["Content-Type"].startswith(
        "application/json"
    )
    assert response.json()["error"] == "insufficient_scope"
