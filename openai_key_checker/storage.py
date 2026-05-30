import sqlite3
import threading
import time
from collections.abc import Iterable
from pathlib import Path

from cryptography.fernet import Fernet

from .crypto import key_hash, mask_key
from .models import CheckResult, KeyRecord


class KeyStorage:
    def __init__(self, db_path: Path, crypto: Fernet):
        self.db_path = db_path
        self.crypto = crypto
        self.db = sqlite3.connect(db_path, check_same_thread=False)
        self.lock = threading.Lock()
        self.init_db()

    def init_db(self) -> None:
        with self.lock:
            self.db.execute(
                """
                CREATE TABLE IF NOT EXISTS keys (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    key_enc TEXT NOT NULL UNIQUE,
                    key_mask TEXT NOT NULL,
                    status TEXT DEFAULT 'unknown',
                    http_code INTEGER,
                    models_count INTEGER,
                    rate_limit_requests TEXT,
                    rate_remaining_requests TEXT,
                    rate_reset_requests TEXT,
                    error TEXT,
                    last_checked TEXT
                )
                """
            )
            self.db.execute(
                """
                CREATE TABLE IF NOT EXISTS settings (
                    name TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
                """
            )
            columns = {
                row[1] for row in self.db.execute("PRAGMA table_info(keys)").fetchall()
            }
            if "key_hash" not in columns:
                self.db.execute("ALTER TABLE keys ADD COLUMN key_hash TEXT")
                self._backfill_hashes()
                self.db.execute(
                    "CREATE INDEX IF NOT EXISTS idx_keys_key_hash ON keys(key_hash)"
                )
            self.db.commit()

    def get_setting(self, name: str, default: str) -> str:
        with self.lock:
            row = self.db.execute(
                "SELECT value FROM settings WHERE name = ?",
                (name,),
            ).fetchone()
        if not row:
            return default
        return row[0]

    def set_setting(self, name: str, value: str) -> None:
        with self.lock:
            self.db.execute(
                """
                INSERT INTO settings (name, value)
                VALUES (?, ?)
                ON CONFLICT(name) DO UPDATE SET value = excluded.value
                """,
                (name, value),
            )
            self.db.commit()

    def save_settings(self, settings: dict[str, str]) -> None:
        with self.lock:
            self.db.executemany(
                """
                INSERT INTO settings (name, value)
                VALUES (?, ?)
                ON CONFLICT(name) DO UPDATE SET value = excluded.value
                """,
                list(settings.items()),
            )
            self.db.commit()

    def add_keys(self, keys: Iterable[str]) -> int:
        return len(self.add_new_keys(keys))

    def add_new_keys(self, keys: Iterable[str]) -> list[str]:
        added_keys = []
        with self.lock:
            for key in keys:
                clean_key = key.strip()
                if self._exists_locked(clean_key):
                    continue
                try:
                    self.db.execute(
                        """
                        INSERT INTO keys (key_enc, key_hash, key_mask)
                        VALUES (?, ?, ?)
                        """,
                        (
                            self.encrypt(clean_key),
                            key_hash(clean_key),
                            mask_key(clean_key),
                        ),
                    )
                    added_keys.append(clean_key)
                except sqlite3.IntegrityError:
                    continue
            self.db.commit()
        return added_keys

    def all_records(self) -> list[KeyRecord]:
        with self.lock:
            rows = self.db.execute(
                """
                SELECT id, key_mask, status, http_code, models_count,
                       rate_limit_requests, rate_remaining_requests,
                       rate_reset_requests, last_checked, error
                FROM keys
                ORDER BY id DESC
                """
            ).fetchall()
        return [KeyRecord(*row) for row in rows]

    def status_counts(self) -> tuple[int, int, int, int]:
        with self.lock:
            total = self.db.execute("SELECT COUNT(*) FROM keys").fetchone()[0]
            valid = self.db.execute(
                "SELECT COUNT(*) FROM keys WHERE status = ?",
                ("valid",),
            ).fetchone()[0]
            invalid = self.db.execute(
                "SELECT COUNT(*) FROM keys WHERE status IN (?, ?)",
                ("invalid", "network_error"),
            ).fetchone()[0]
        unknown = total - valid - invalid
        return total, valid, invalid, unknown

    def all_keys(self) -> list[tuple[int, str]]:
        with self.lock:
            rows = self.db.execute("SELECT id, key_enc FROM keys ORDER BY id").fetchall()

        keys = []
        for row_id, encrypted in rows:
            try:
                keys.append((row_id, self.decrypt(encrypted)))
            except Exception:
                continue
        return keys

    def unchecked_keys(self) -> list[tuple[int, str]]:
        with self.lock:
            rows = self.db.execute(
                """
                SELECT id, key_enc
                FROM keys
                WHERE status IS NULL OR status = ?
                ORDER BY id
                """,
                ("unknown",),
            ).fetchall()

        keys = []
        for row_id, encrypted in rows:
            try:
                keys.append((row_id, self.decrypt(encrypted)))
            except Exception:
                continue
        return keys

    def key_by_id(self, row_id: int) -> str | None:
        with self.lock:
            row = self.db.execute(
                "SELECT key_enc FROM keys WHERE id = ?",
                (row_id,),
            ).fetchone()
        if not row:
            return None
        try:
            return self.decrypt(row[0])
        except Exception:
            return None

    def delete(self, row_id: int) -> None:
        with self.lock:
            self.db.execute("DELETE FROM keys WHERE id = ?", (row_id,))
            self.db.commit()

    def delete_invalid(self) -> int:
        with self.lock:
            cursor = self.db.execute("DELETE FROM keys WHERE status = ?", ("invalid",))
            self.db.commit()
        return cursor.rowcount

    def clear(self) -> int:
        with self.lock:
            cursor = self.db.execute("DELETE FROM keys")
            self.db.commit()
        return cursor.rowcount

    def save_result(self, key: str, result: CheckResult) -> tuple[str | None, str]:
        clean_key = key.strip()
        now = time.strftime("%Y-%m-%d %H:%M:%S")

        with self.lock:
            row = self.db.execute(
                "SELECT id, status FROM keys WHERE key_hash = ?",
                (key_hash(clean_key),),
            ).fetchone()

            if row:
                self.db.execute(
                    """
                    UPDATE keys
                    SET status = ?, http_code = ?, models_count = ?,
                        rate_limit_requests = ?, rate_remaining_requests = ?,
                        rate_reset_requests = ?, error = ?, last_checked = ?
                    WHERE id = ?
                    """,
                    (
                        result.status,
                        result.http_code,
                        result.models_count,
                        result.limit,
                        result.remaining,
                        result.reset,
                        result.error,
                        now,
                        row[0],
                    ),
                )
                previous_status = row[1]
            else:
                self.db.execute(
                    """
                    INSERT INTO keys (
                        key_enc, key_hash, key_mask, status, http_code, models_count,
                        rate_limit_requests, rate_remaining_requests,
                        rate_reset_requests, error, last_checked
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        self.encrypt(clean_key),
                        key_hash(clean_key),
                        mask_key(clean_key),
                        result.status,
                        result.http_code,
                        result.models_count,
                        result.limit,
                        result.remaining,
                        result.reset,
                        result.error,
                        now,
                    ),
                )
                previous_status = None
            self.db.commit()
        return previous_status, result.status

    def can_decrypt_existing_keys(self) -> bool:
        with self.lock:
            rows = self.db.execute("SELECT key_enc FROM keys").fetchall()

        for (encrypted,) in rows:
            try:
                self.decrypt(encrypted)
            except Exception:
                return False
        return True

    def encrypt(self, key: str) -> str:
        return self.crypto.encrypt(key.encode("utf-8")).decode("utf-8")

    def decrypt(self, encrypted: str) -> str:
        return self.crypto.decrypt(encrypted.encode("utf-8")).decode("utf-8")

    def close(self) -> None:
        with self.lock:
            self.db.close()

    def _backfill_hashes(self) -> None:
        rows = self.db.execute("SELECT id, key_enc FROM keys WHERE key_hash IS NULL").fetchall()
        for row_id, encrypted in rows:
            try:
                self.db.execute(
                    "UPDATE keys SET key_hash = ? WHERE id = ?",
                    (key_hash(self.decrypt(encrypted)), row_id),
                )
            except Exception:
                continue

    def _exists_locked(self, key: str) -> bool:
        return (
            self.db.execute(
                "SELECT 1 FROM keys WHERE key_hash = ? LIMIT 1",
                (key_hash(key),),
            ).fetchone()
            is not None
        )
