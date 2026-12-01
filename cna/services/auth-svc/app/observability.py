
import json
from datetime import datetime, timezone

from prometheus_client import Counter


AUTH_REQUESTS = Counter(
    "auth_requests_total",
    "Total de decisiones de autenticacion y autorizacion",
    ["result"]
)

AUTH_TOKENS_ISSUED = Counter(
    "auth_tokens_issued_total",
    "Total de tokens JWT emitidos correctamente"
)


for result in (
    "success",
    "invalid_client",
    "invalid_token",
    "insufficient_scope",
    "revoked",
    "error"
):
    AUTH_REQUESTS.labels(result=result)


def record_decision(
    result,
    client_id=None,
    jti=None,
    operation="validate"
):
    AUTH_REQUESTS.labels(result=result).inc()

    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "service": "auth-svc",
        "event": "auth_decision",
        "operation": operation,
        "client_id": client_id,
        "jti": jti,
        "result": result
    }

    print(
        json.dumps(event, ensure_ascii=False),
        flush=True
    )


def record_issued_token(client_id, jti):
    AUTH_TOKENS_ISSUED.inc()

    record_decision(
        result="success",
        client_id=client_id,
        jti=jti,
        operation="issue_token"
    )
