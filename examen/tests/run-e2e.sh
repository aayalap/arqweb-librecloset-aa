
#!/usr/bin/env bash

set -Eeuo pipefail

cd "$(dirname "$0")/../.."

PYTHON="${PYTHON:-python3}"

export E2E_PROJECT="examen-c-$$"
export E2E_DIR="$(mktemp -d)"

export E2E_JWT_SECRET="$(openssl rand -hex 32)"
export E2E_CLIENT_SECRET="$(openssl rand -hex 24)"

# Evitar construcciones paralelas excesivas.
export COMPOSE_PARALLEL_LIMIT=1

COMPOSE=(
    docker --context default compose
    -p "$E2E_PROJECT"
    -f examen/docker-compose.yml
)

cleanup() {
    local rc=$?

    trap - EXIT

    if [[ "$rc" != "0" ]]; then
        echo "La ejecucion E2E ha fallado."
        "${COMPOSE[@]}" ps -a || true
        "${COMPOSE[@]}" logs --tail 30 || true
    fi

    echo "=== LIMPIANDO ENTORNO TEMPORAL ==="

    "${COMPOSE[@]}" down -v --remove-orphans || true

    rm -rf -- "$E2E_DIR"

    exit "$rc"
}

trap cleanup EXIT

mkdir -p resultados

rm -f resultados/e2e.xml

echo "=== PREPARANDO ENTORNO E2E ==="

"$PYTHON" examen/tests/e2e/prepare_gateway.py

echo "=== CONSTRUYENDO IMAGENES E2E ==="

"${COMPOSE[@]}" build

echo "=== LEVANTANDO SERVICIOS REALES ==="

"${COMPOSE[@]}" up \
    -d \
    --no-build \
    --wait \
    --wait-timeout 240

echo "=== ESTADO DE LOS CONTENEDORES ==="

"${COMPOSE[@]}" ps -a

echo "=== VALIDANDO NGINX ==="

"${COMPOSE[@]}" exec -T gateway nginx -t

echo "=== CREANDO CLIENTES DE PRUEBA ==="

"${COMPOSE[@]}" exec -T auth-svc python - <<'PY'
import os

from app.security import hash_secret
from app.storage import init_db, save_client

init_db()

hashed = hash_secret(
    os.environ["E2E_CLIENT_SECRET"]
)

clients = {
    "cliente-calendar": ["calendar:read"],
    "cliente-consulta": [
        "stats:read",
        "weather:read"
    ],
    "cliente-admin": [
        "calendar:read",
        "stats:read",
        "weather:read",
        "auth:revoke"
    ]
}

for client_id, scopes in clients.items():
    save_client(client_id, hashed, scopes)

print("Tres clientes de prueba creados")
PY

ADDRESS="$("${COMPOSE[@]}" port gateway 443)"

export E2E_URL="https://${ADDRESS}"

echo "=== EJECUTANDO PRUEBAS E2E ==="
echo "Gateway de pruebas: $E2E_URL"

"$PYTHON" -m pytest \
    examen/tests/e2e/test_gateway.py \
    -v \
    --junitxml=resultados/e2e.xml
