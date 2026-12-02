
import os
import shutil
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]

SOURCE = (
    ROOT
    / "cna"
    / "deploy"
    / "vm1"
    / "nginx"
)

TARGET = Path(os.environ["E2E_DIR"])

TARGET.mkdir(parents=True, exist_ok=True)

config = (SOURCE / "api-librecloset").read_text()

replacements = {
    "192.168.56.11:8001": "calendar-svc:8000",
    "192.168.56.11:8002": "wear-stats-svc:8000",
    "192.168.56.11:8006": "auth-svc:8000",
    "192.168.56.11:8003": "weather-svc:8000"
}

for original, replacement in replacements.items():
    if original not in config:
        raise RuntimeError(
            f"No se encontro upstream esperado: {original}"
        )

    config = config.replace(original, replacement)

# En E2E no se necesitan tres replicas de weather.
config = "\n".join(
    line
    for line in config.splitlines()
    if "192.168.56.11:8004" not in line
    and "192.168.56.11:8005" not in line
)

# El gateway del examen conserva las reglas de auth_request.
# Se agrega un virtual host para el monolito simulado.
config += """

server {
    listen 443 ssl;
    server_name librecloset.arqweb.test;

    ssl_certificate /etc/nginx/ssl/librecloset/librecloset.crt;
    ssl_certificate_key /etc/nginx/ssl/librecloset/librecloset.key;
    ssl_protocols TLSv1.3;

    location / {
        proxy_pass http://backend:8000;
    }
}
"""

if "192.168.56.11" in config:
    raise RuntimeError(
        "Quedaron direcciones de produccion en la configuracion"
    )

(TARGET / "api.conf").write_text(config + "\n")

shutil.copytree(
    SOURCE / "api-routes",
    TARGET / "api-routes",
    dirs_exist_ok=True
)

# Certificado TLS temporal, exclusivo para las pruebas.
subprocess.run(
    [
        "openssl", "req",
        "-x509",
        "-newkey", "rsa:2048",
        "-nodes",
        "-days", "1",
        "-keyout", str(TARGET / "librecloset.key"),
        "-out", str(TARGET / "librecloset.crt"),
        "-subj", "/CN=localhost",
        "-addext", "subjectAltName=DNS:localhost,IP:127.0.0.1"
    ],
    check=True,
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL
)

print("Configuracion E2E generada correctamente")
