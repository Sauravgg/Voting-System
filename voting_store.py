"""SQLite-backed data layer for the local voting-system demonstration."""
import hashlib
import hmac
import secrets
import sqlite3
from contextlib import contextmanager
from pathlib import Path

PBKDF2_ITERATIONS = 200_000


class AlreadyVotedError(ValueError):
    """Raised when a voter attempts to submit more than one vote."""


class VotingStore:
    def __init__(self, database_path="voting.db"):
        self.database_path = str(database_path)
        Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    @contextmanager
    def _connection(self):
        connection = sqlite3.connect(self.database_path, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def initialize(self):
        with self._connection() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS voters (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL COLLATE NOCASE UNIQUE,
                    salt BLOB NOT NULL,
                    password_hash BLOB NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS candidates (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL UNIQUE
                )
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS votes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    voter_id INTEGER NOT NULL UNIQUE REFERENCES voters(id),
                    candidate_id TEXT NOT NULL REFERENCES candidates(id),
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            """)
            db.executemany(
                "INSERT OR IGNORE INTO candidates (id, name) VALUES (?, ?)",
                [("1", "Candidate One"), ("2", "Candidate Two")],
            )

    @staticmethod
    def _hash_password(password, salt):
        return hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS
        )

    def register(self, username, password):
        username = username.strip()
        if len(username) < 3:
            raise ValueError("Username must contain at least 3 characters.")
        if len(username) > 40:
            raise ValueError("Username must be 40 characters or fewer.")
        if len(password) < 8:
            raise ValueError("Password must contain at least 8 characters.")
        salt = secrets.token_bytes(16)
        password_hash = self._hash_password(password, salt)
        try:
            with self._connection() as db:
                cursor = db.execute(
                    "INSERT INTO voters (username, salt, password_hash) VALUES (?, ?, ?)",
                    (username, salt, password_hash),
                )
                return cursor.lastrowid
        except sqlite3.IntegrityError as exc:
            raise ValueError("That username is already registered.") from exc

    def authenticate(self, username, password):
        with self._connection() as db:
            voter = db.execute(
                "SELECT id, salt, password_hash FROM voters WHERE username = ?",
                (username.strip(),),
            ).fetchone()
        if voter is None:
            return None
        candidate_hash = self._hash_password(password, voter["salt"])
        if hmac.compare_digest(candidate_hash, voter["password_hash"]):
            return voter["id"]
        return None

    def candidates(self):
        with self._connection() as db:
            rows = db.execute("SELECT id, name FROM candidates ORDER BY id").fetchall()
        return [(row["id"], row["name"]) for row in rows]

    def has_voted(self, voter_id):
        with self._connection() as db:
            row = db.execute(
                "SELECT 1 FROM votes WHERE voter_id = ?", (voter_id,)
            ).fetchone()
        return row is not None

    def cast_vote(self, voter_id, candidate_id):
        try:
            with self._connection() as db:
                db.execute(
                    "INSERT INTO votes (voter_id, candidate_id) VALUES (?, ?)",
                    (voter_id, str(candidate_id)),
                )
        except sqlite3.IntegrityError as exc:
            raise AlreadyVotedError(
                "A vote has already been recorded for this account, or the candidate is invalid."
            ) from exc

    def results(self):
        with self._connection() as db:
            rows = db.execute("""
                SELECT candidates.id, candidates.name, COUNT(votes.id) AS vote_count
                FROM candidates
                LEFT JOIN votes ON votes.candidate_id = candidates.id
                GROUP BY candidates.id, candidates.name
                ORDER BY candidates.id
            """).fetchall()
        return [(row["name"], row["vote_count"]) for row in rows]
