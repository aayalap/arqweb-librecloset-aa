
#!/usr/bin/env bash

set -euo pipefail

CERT="/etc/nginx/ssl/librecloset/librecloset.crt"
API="https://api.librecloset.arqweb.test"
MONOLITH="https://librecloset.arqweb.test/"
CONTAINER="vm2-auth-svc-1"

TOKEN=$(python3 -c '
import json
from pathlib import Path

path = Path.home() / ".librecloset-examen/token-admin.json"
print(json.loads(path.read_text())["access_token"])
')

RESULT="examen/evidencias/EX-C-E1-fail-closed.csv"

mkdir -p examen/evidencias

echo "fase,timestamp,calendar,stats,weather,monolito" > "$RESULT"

api_status() {
    curl --cacert "$CERT" \
        --max-time 8 \
        -s -o /dev/null \
        -w '%{http_code}' \
        -H "Authorization: Bearer $TOKEN" \
        "$API/$1" || true
}

mono_status() {
    curl --cacert "$CERT" \
        --max-time 8 \
        -s -o /dev/null \
        -w '%{http_code}' \
        "$MONOLITH" || true
}

sample() {
    local phase="$1"

    CAL=$(api_status "v2/calendar")
    STATS=$(api_status "v2/stats/outfits/top")
    WEATHER=$(api_status "v2/weather?lat=-25.28&lon=-57.63&days=1")
    MONO=$(mono_status)

    echo "$phase,$(date -Iseconds),$CAL,$STATS,$WEATHER,$MONO" |
        tee -a "$RESULT"
}

restore() {
    docker --context cna-node1 start "$CONTAINER" >/dev/null || true
}

echo "=== PRUEBA R3: FAIL-CLOSED ==="

echo "=== ANTES DE LA CAIDA ==="
sample "antes"

if [[ "$CAL,$STATS,$WEATHER,$MONO" != "200,200,200,200" ]]; then
    echo "ERROR: estado inicial incorrecto"
    exit 1
fi

trap restore EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

echo "=== DETENIENDO AUTH-SVC ==="

docker --context cna-node1 stop "$CONTAINER"

START=$(date +%s)
FAILURES=0

echo "=== DURANTE LA CAIDA: 60 SEGUNDOS ==="

while (( $(date +%s) - START < 60 )); do
    sample "caida"

    if [[ "$CAL,$STATS,$WEATHER,$MONO" != "503,503,503,200" ]]; then
        FAILURES=$((FAILURES + 1))
    fi

    sleep 2
done

DOWNTIME=$(($(date +%s) - START))

echo "Indisponibilidad: $DOWNTIME segundos"

echo "=== RESTAURANDO AUTH-SVC ==="

RECOVERY_START=$(date +%s)

docker --context cna-node1 start "$CONTAINER"

RECOVERED=0

while (( $(date +%s) - RECOVERY_START < 60 )); do
    sample "recuperacion"

    if [[ "$CAL,$STATS,$WEATHER,$MONO" == "200,200,200,200" ]]; then
        RECOVERED=1
        break
    fi

    sleep 1
done

RECOVERY_TIME=$(($(date +%s) - RECOVERY_START))

echo "=== RESULTADO FINAL ==="
echo "Muestras incorrectas durante la caida: $FAILURES"
echo "Tiempo de recuperacion observado: $RECOVERY_TIME segundos"
echo "Archivo de resultados: $RESULT"

if [[ "$FAILURES" == "0" && "$RECOVERED" == "1" ]]; then
    echo "RESULTADO R3: PASA"
else
    echo "RESULTADO R3: FALLA"
    exit 1
fi
