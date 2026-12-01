
import secrets

from app.security import hash_secret
from app.storage import init_db, get_client, save_client


CLIENTS = {
    "cliente-calendar": [
        "calendar:read"
    ],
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


def main():
    init_db()

    for client_id, scopes in CLIENTS.items():
        if get_client(client_id):
            print(f"{client_id}: ya existe")
            continue

        secret = secrets.token_urlsafe(32)

        save_client(
            client_id,
            hash_secret(secret),
            scopes
        )

        print(f"client_id: {client_id}")
        print(f"client_secret: {secret}")
        print(f"scope: {' '.join(scopes)}")
        print("-" * 40)


if __name__ == "__main__":
    main()
