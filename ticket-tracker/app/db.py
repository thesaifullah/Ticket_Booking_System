"""SQLite storage layer.

Every function takes the database path explicitly so tests can point at a
temporary file (pytest's ``tmp_path``) and never touch the real tickets.db.
All SQL uses ``?`` placeholders -- values are never formatted into the query.
"""
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Iterator, Optional

from dotenv import load_dotenv

load_dotenv()

DEFAULT_DB_PATH = "tickets.db"


def get_db_path() -> str:
    """Return the database path from the DB_PATH env var (or the default)."""
    return os.getenv("DB_PATH", DEFAULT_DB_PATH)


@contextmanager
def connect(db_path: str) -> Iterator[sqlite3.Connection]:
    """Open a connection, commit on success, roll back on error, always close."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: str) -> None:
    """Create the tickets table if it does not exist yet."""
    with connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tickets (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                title       TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                priority    TEXT NOT NULL DEFAULT 'medium',
                status      TEXT NOT NULL DEFAULT 'open',
                created_at  TEXT NOT NULL
            )
            """
        )


def create_ticket(
    db_path: str, title: str, description: str = "", priority: str = "medium"
) -> dict:
    """Insert a new ticket (status starts as 'open') and return it."""
    created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with connect(db_path) as conn:
        cursor = conn.execute(
            "INSERT INTO tickets (title, description, priority, status, created_at) "
            "VALUES (?, ?, ?, 'open', ?)",
            (title, description, priority, created_at),
        )
        ticket_id = cursor.lastrowid
    return get_ticket(db_path, ticket_id)


def get_ticket(db_path: str, ticket_id: int) -> Optional[dict]:
    """Return one ticket as a dict, or None if the ID does not exist."""
    with connect(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM tickets WHERE id = ?", (ticket_id,)
        ).fetchone()
    return dict(row) if row else None


def list_tickets(
    db_path: str, status: Optional[str] = None, priority: Optional[str] = None
) -> list[dict]:
    """Return tickets (oldest first), optionally filtered by status/priority."""
    query = "SELECT * FROM tickets"
    clauses, params = [], []
    if status is not None:
        clauses.append("status = ?")
        params.append(status)
    if priority is not None:
        clauses.append("priority = ?")
        params.append(priority)
    if clauses:
        query += " WHERE " + " AND ".join(clauses)
    query += " ORDER BY id"
    with connect(db_path) as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(row) for row in rows]


def update_ticket(
    db_path: str,
    ticket_id: int,
    status: Optional[str] = None,
    priority: Optional[str] = None,
) -> Optional[dict]:
    """Update status and/or priority of a ticket.

    Only the fields that are not None are changed. Returns the updated ticket,
    or None if no ticket has that ID (the API turns that into a 404).
    """
    # Column names below are hard-coded; only the *values* come from the caller
    # and those are bound with ? placeholders, so this is safe from SQL injection.
    assignments, params = [], []
    if status is not None:
        assignments.append("status = ?")
        params.append(status)
    if priority is not None:
        assignments.append("priority = ?")
        params.append(priority)

    if not assignments:  # nothing to change -- just report the current row
        return get_ticket(db_path, ticket_id)

    params.append(ticket_id)
    with connect(db_path) as conn:
        cursor = conn.execute(
            f"UPDATE tickets SET {', '.join(assignments)} WHERE id = ?", params
        )
        if cursor.rowcount == 0:  # no row matched this ID
            return None
    return get_ticket(db_path, ticket_id)


def delete_ticket(db_path: str, ticket_id: int) -> bool:
    """Delete a ticket. Returns True if it existed, False otherwise."""
    with connect(db_path) as conn:
        cursor = conn.execute("DELETE FROM tickets WHERE id = ?", (ticket_id,))
        return cursor.rowcount > 0
