
import base64
import json
import os
import ssl
import subprocess
import time
import uuid
from pathlib import Path

import httpx
import jwt
import pytest
from prometheus_client.parser import text_string_to_metric_families


URL = os.environ["E2E_URL"]
SECRET = os.environ["E2E_CLIENT_SECRET"]
JWT_SECRET = os.environ["E2E_JWT_SECRET"]

API_HOST = "api.librecloset.arqweb.test"
MONOLITH_HOST = "librecloset.arqweb.test"

COMPOSE = [
    "docker", "--context", "default",
    "compose",
    "-p", os.environ["E2E_PROJECT"],
    "-f", "examen/docker-compose.yml"
]

CALENDAR = "/v2/calendar"
CALENDAR_TODAY = "/v2/calendar/today"
STATS = "/v2/stats/outfits/top"
STATS_DETAIL = "/v2/stats/outfits/1"
WEATHER = "/v2/weather?lat=-25.28&lon=-57.63&days=1"

ROUTES = [
    CALENDAR,
    CALENDAR_TODAY,
    STATS,
    STATS_DETAIL,
    WEATHER
]


@pytest.fixture(scope="module")
def client():
    context = ssl.create_default_context(
        cafile=str(
            Path(os.environ["E2E_DIR"])
            / "librecloset.crt"
        )
    )

    with httpx.Client(
        base_url=URL,
        verify=context,
        trust_env=False,
        timeout=10
    ) as http:
        yield http


def request(
    client, method, path,
    token=None, host=API_HOST,
    extra_headers=None, **kwargs
):
    headers = {"Host": host}

    if token is not None:
        headers["Authorization"] = f"Bearer {token}"

    if extra_headers:
        headers.update(extra_headers)

    time.sleep(0.07)

    return client.request(
        method,
        path,
        headers=headers,
        **kwargs
    )


def issue(client, client_id):
    response = request(
        client,
        "POST",
        "/v2/auth/token",
        data={
            "client_id": client_id,
            "client_secret": SECRET,
            "grant_type": "client_credentials"
        }
    )

    assert response.status_code == 200
    assert response.json()["expires_in"] == 900
    assert response.json()["token_type"] == "Bearer"

    return response.json()["access_token"]


def claims(token):
    return jwt.decode(
        token,
        JWT_SECRET,
        algorithms=["HS256"]
    )


def assert_401(response):
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert response.headers["Content-Type"].startswith(
        "application/json"
    )
    assert response.json()["error"] == "invalid_token"


def assert_403(response):
    assert response.status_code == 403
    assert response.headers["Content-Type"].startswith(
        "application/json"
    )
    assert response.json()["error"] == "insufficient_scope"


def assert_503(response):
    assert response.status_code == 503
    assert response.headers["Content-Type"].startswith(
        "application/json"
    )
    assert response.json()["error"] == "service_unavailable"


def compose(*args):
    return subprocess.run(
        COMPOSE + list(args),
        check=True,
        capture_output=True,
        text=True
    ).stdout


# T1: emision y acceso a microservicios reales.

def test_t1_authentication(client):
    token = issue(client, "cliente-admin")

    expected = {
        CALENDAR: 200,
        CALENDAR_TODAY: 404,
        STATS: 200,
        STATS_DETAIL: 404,
        WEATHER: 200
    }

    for route, status in expected.items():
        response = request(
            client, "GET", route, token=token
        )

        assert response.status_code == status, route

        if status == 404:
            assert response.json()["error"] == "not_found"

        assert_401(
            request(client, "GET", route)
        )

    # Comprobar respuestas reales de los servicios.
    calendar = request(
        client, "GET", CALENDAR, token=token
    ).json()

    assert calendar["count"] == 0
    assert calendar["entries"] == []

    stats = request(
        client, "GET", STATS, token=token
    ).json()

    assert stats["count"] == 0
    assert stats["outfits"] == []

    weather = request(
        client, "GET", WEATHER, token=token
    ).json()

    assert len(weather["days"]) == 1
    assert weather["days"][0]["temperature_max"] == 30.0

    for route in ["/v2", "/v2/", "/v2/no-existe"]:
        assert_401(
            request(client, "GET", route)
        )

    response = request(
        client,
        "GET",
        "/_auth_validate",
        token=token
    )

    assert response.status_code == 404


# T2: rechazo de tokens invalidos.

def test_t2_invalid_tokens(client):
    valid = issue(client, "cliente-calendar")

    assert request(
        client, "GET", CALENDAR, token=valid
    ).status_code == 200

    now = int(time.time())

    expired_claims = {
        "sub": "cliente-calendar",
        "scope": "calendar:read",
        "iat": now - 1000,
        "exp": now - 100,
        "jti": str(uuid.uuid4())
    }

    expired = jwt.encode(
        expired_claims,
        JWT_SECRET,
        algorithm="HS256"
    )

    header, payload, signature = valid.split(".")

    # Alterar un byte del payload sin modificar la firma.
    padding = "=" * (-len(payload) % 4)

    payload_bytes = base64.urlsafe_b64decode(
        payload + padding
    )

    altered = payload_bytes.replace(
        b"calendar:read",
        b"calendar:reax",
        1
    )

    assert altered != payload_bytes

    modified_payload = (
        base64.urlsafe_b64encode(altered)
        .decode()
        .rstrip("=")
    )

    tampered = (
        f"{header}.{modified_payload}.{signature}"
    )

    unsigned = jwt.encode(
        claims(valid),
        key="",
        algorithm="none"
    )

    for token in [expired, tampered, unsigned]:
        assert_401(
            request(
                client,
                "GET",
                CALENDAR,
                token=token
            )
        )


# T3: detener auth-svc y verificar fail-closed.

def test_t3_fail_closed(client):
    token = issue(client, "cliente-admin")

    assert request(
        client, "GET", CALENDAR, token=token
    ).status_code == 200

    compose("stop", "-t", "2", "auth-svc")

    try:
        for route in ROUTES + ["/v2/no-existe"]:

            response = request(
                client,
                "GET",
                route,
                token=token
            )

            assert_503(response)

        assert_503(
            request(client, "GET", CALENDAR)
        )

        response = request(
            client,
            "POST",
            "/v2/auth/revoke",
            token=token,
            json={"jti": claims(token)["jti"]}
        )

        assert_503(response)

        # El monolito simulado sigue disponible.
        response = request(
            client,
            "GET",
            "/",
            host=MONOLITH_HOST
        )

        assert response.status_code == 200
        assert response.json()["status"] == "ok"

    finally:
        compose("start", "auth-svc")

        deadline = time.monotonic() + 45
        recovered = False

        while time.monotonic() < deadline:
            try:
                response = request(
                    client,
                    "GET",
                    CALENDAR,
                    token=token
                )

                if response.status_code == 200:
                    recovered = True
                    break

            except httpx.RequestError:
                pass

            time.sleep(1)

        assert recovered, "auth-svc no se recupero"


# T4: permisos y revocacion.

def test_t4_scopes_and_revocation(client):
    tokens = {
        name: issue(client, name)
        for name in [
            "cliente-calendar",
            "cliente-consulta",
            "cliente-admin"
        ]
    }

    matrix = {
        "cliente-calendar": [200, 403, 403],
        "cliente-consulta": [403, 200, 200],
        "cliente-admin": [200, 200, 200]
    }

    for name, expected_codes in matrix.items():
        for route, expected in zip(
            [CALENDAR, STATS, WEATHER],
            expected_codes
        ):
            response = request(
                client,
                "GET",
                route,
                token=tokens[name]
            )

            assert response.status_code == expected

            if expected == 403:
                assert_403(response)

    calendar = tokens["cliente-calendar"]
    admin = tokens["cliente-admin"]

    jti = claims(calendar)["jti"]

    # El cliente no puede reemplazar el scope exigido.
    response = request(
        client,
        "GET",
        STATS,
        token=calendar,
        extra_headers={
            "X-Required-Scope": "calendar:read"
        }
    )

    assert_403(response)

    # Revocacion sin permiso.
    response = request(
        client,
        "POST",
        "/v2/auth/revoke",
        token=calendar,
        json={"jti": jti}
    )

    assert_403(response)

    assert request(
        client, "GET", CALENDAR, token=calendar
    ).status_code == 200

    started = time.monotonic()

    response = request(
        client,
        "POST",
        "/v2/auth/revoke",
        token=admin,
        json={"jti": jti}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "revoked"

    response = request(
        client, "GET", CALENDAR, token=calendar
    )

    elapsed = time.monotonic() - started

    assert_401(response)
    assert elapsed <= 5

    assert request(
        client, "GET", CALENDAR, token=admin
    ).status_code == 200

    print(
        f"Revocacion E2E: {elapsed * 1000:.3f} ms"
    )


# R5: metricas y logs de auth-svc.

def read_metrics():
    output = compose(
        "exec", "-T", "auth-svc",
        "python", "-c",
        "import urllib.request; "
        "print(urllib.request.urlopen("
        "'http://127.0.0.1:8000/metrics'"
        ").read().decode())"
    )

    values = {}

    for family in text_string_to_metric_families(output):
        for sample in family.samples:
            values[
                (
                    sample.name,
                    sample.labels.get("result")
                )
            ] = sample.value

    return values


def test_r5_observability(client):
    before = read_metrics()

    token = issue(client, "cliente-calendar")
    token_jti = claims(token)["jti"]

    assert request(
        client, "GET", CALENDAR, token=token
    ).status_code == 200

    assert_401(
        request(client, "GET", CALENDAR)
    )

    assert_403(
        request(
            client,
            "GET",
            STATS,
            token=token
        )
    )

    after = read_metrics()

    expected = {
        ("auth_tokens_issued_total", None): 1,
        ("auth_requests_total", "success"): 2,
        ("auth_requests_total", "invalid_token"): 1,
        ("auth_requests_total", "insufficient_scope"): 1
    }

    for key, increase in expected.items():
        assert after[key] - before[key] == increase

    raw = compose(
        "logs", "--no-color", "--no-log-prefix",
        "auth-svc"
    )

    events = [
        json.loads(line)
        for line in raw.splitlines()
        if '"event": "auth_decision"' in line
    ]

    assert events

    for event in events:
        assert {
            "client_id", "jti", "result"
        }.issubset(event)

    related = [
        event for event in events
        if event["jti"] == token_jti
    ]

    assert any(
        event["operation"] == "issue_token"
        and event["result"] == "success"
        for event in related
    )

    assert any(
        event["result"] == "insufficient_scope"
        for event in related
    )

    assert token not in raw
    assert SECRET not in raw
    assert JWT_SECRET not in raw
