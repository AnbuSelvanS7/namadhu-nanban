"""Persistence layer. All SQL lives in this file and nowhere else."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from typing import Iterator

from app.models import (
    STATUS_AVAILABLE,
    STATUS_CLAIMED,
    Offer,
    from_iso,
    to_iso,
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS offers (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    servings    INTEGER NOT NULL CHECK (servings > 0),
    area        TEXT NOT NULL,
    contact     TEXT NOT NULL,
    pickup_by   TEXT NOT NULL,
    created_at  TEXT NOT NULL,
    status      TEXT NOT NULL DEFAULT 'available',
    claimed_by  TEXT,
    claimed_at  TEXT
);
CREATE INDEX IF NOT EXISTS idx_offers_status_pickup ON offers (status, pickup_by);
"""


def _escape_like(text: str) -> str:
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class OfferRepository:
    """Stores and retrieves offers from SQLite."""

    def __init__(self, db_path: str | Path) -> None:
        self._db_path = str(db_path)
        Path(self._db_path).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.executescript(SCHEMA)

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        # One short-lived connection per operation keeps this safe across threads.
        conn = sqlite3.connect(self._db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def add(self, offer: Offer) -> Offer:
        with self._connect() as conn:
            cursor = conn.execute(
                "INSERT INTO offers (title, description, servings, area, contact, "
                "pickup_by, created_at, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    offer.title,
                    offer.description,
                    offer.servings,
                    offer.area,
                    offer.contact,
                    to_iso(offer.pickup_by),
                    to_iso(offer.created_at),
                    offer.status,
                ),
            )
            return replace(offer, id=cursor.lastrowid)

    def get(self, offer_id: int) -> Offer | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM offers WHERE id = ?", (offer_id,)).fetchone()
        return self._to_offer(row) if row else None

    def list_available(self, now: datetime, area: str | None = None) -> list[Offer]:
        """Open, unexpired offers. The ones expiring soonest come first."""
        query = "SELECT * FROM offers WHERE status = ? AND pickup_by > ?"
        params: list = [STATUS_AVAILABLE, to_iso(now)]
        if area:
            query += " AND LOWER(area) LIKE ? ESCAPE '\\'"
            params.append(f"%{_escape_like(area.lower())}%")
        query += " ORDER BY pickup_by ASC"
        with self._connect() as conn:
            return [self._to_offer(row) for row in conn.execute(query, params)]

    def claim(self, offer_id: int, claimer: str, now: datetime) -> bool:
        """Atomically claim an offer. Returns False if someone else got there first."""
        with self._connect() as conn:
            cursor = conn.execute(
                "UPDATE offers SET status = ?, claimed_by = ?, claimed_at = ? "
                "WHERE id = ? AND status = ? AND pickup_by > ?",
                (
                    STATUS_CLAIMED,
                    claimer,
                    to_iso(now),
                    offer_id,
                    STATUS_AVAILABLE,
                    to_iso(now),
                ),
            )
            return cursor.rowcount == 1

    def stats(self, now: datetime) -> dict:
        with self._connect() as conn:
            open_offers = conn.execute(
                "SELECT COUNT(*) FROM offers WHERE status = ? AND pickup_by > ?",
                (STATUS_AVAILABLE, to_iso(now)),
            ).fetchone()[0]
            meals = conn.execute(
                "SELECT COALESCE(SUM(servings), 0) FROM offers WHERE status = ?",
                (STATUS_CLAIMED,),
            ).fetchone()[0]
        return {"open_offers": open_offers, "meals_shared": meals}

    @staticmethod
    def _to_offer(row: sqlite3.Row) -> Offer:
        return Offer(
            id=row["id"],
            title=row["title"],
            description=row["description"],
            servings=row["servings"],
            area=row["area"],
            contact=row["contact"],
            pickup_by=from_iso(row["pickup_by"]),
            created_at=from_iso(row["created_at"]),
            status=row["status"],
            claimed_by=row["claimed_by"],
        )
