
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from app.config import DATABASE_PATH


@contextmanager
def connect():
    db = sqlite3.connect(DATABASE_PATH, timeout=5)
    db.row_factory = sqlite3.Row

    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def init_db():
    Path(DATABASE_PATH).parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with connect() as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS clients (
                client_id TEXT PRIMARY KEY,
                secret_hash TEXT NOT NULL,
                scope TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS revoked_tokens (
                jti TEXT PRIMARY KEY,
                expires_at INTEGER NOT NULL
            );
        """)


def save_client(client_id, secret_hash, scopes):
    with connect() as db:
        db.execute("""
            INSERT INTO clients (
                client_id, secret_hash, scope
            )
            VALUES (?, ?, ?)
            ON CONFLICT(client_id) DO UPDATE SET
                secret_hash = excluded.secret_hash,
                scope = excluded.scope
        """, (
            client_id,
            secret_hash,
            " ".join(scopes)
        ))


def get_client(client_id):
    with connect() as db:
        row = db.execute("""
            SELECT client_id, secret_hash, scope
            FROM clients
            WHERE client_id = ?
        """, (client_id,)).fetchone()

        return dict(row) if row else None


def revoke_token(jti, expires_at):
    with connect() as db:
        db.execute("""
            INSERT OR IGNORE INTO revoked_tokens
            (jti, expires_at)
            VALUES (?, ?)
        """, (jti, expires_at))


def is_revoked(jti):
    with connect() as db:
        row = db.execute("""
            SELECT jti FROM revoked_tokens
            WHERE jti = ?
        """, (jti,)).fetchone()

        return row is not None
