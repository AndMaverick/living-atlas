"""A SQLite index built from the claims log. The log stays the source of truth."""
from __future__ import annotations

import sqlite3
from typing import Optional

from .model import RANK, STATUSES, check_date, normalize_known
from .store import Atlas


def build_index(atlas: Atlas, path: str = ":memory:") -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.execute("DROP TABLE IF EXISTS claims")
    conn.execute(
        "CREATE TABLE claims (id TEXT PRIMARY KEY, subject TEXT NOT NULL, predicate TEXT NOT NULL, "
        "object TEXT NOT NULL, valid_from TEXT NOT NULL, valid_to TEXT, recorded_at TEXT NOT NULL, "
        "superseded_at TEXT, status TEXT NOT NULL, backfilled INTEGER NOT NULL)"
    )
    conn.executemany(
        "INSERT INTO claims VALUES (?,?,?,?,?,?,?,?,?,?)",
        [
            (c.id, c.subject, c.predicate, c.object, c.valid_from, c.valid_to, c.recorded_at,
             atlas.superseded_at(c.id), c.status, int(c.backfilled))
            for c in atlas.all_claims()
        ],
    )
    conn.execute("CREATE INDEX claims_subject ON claims(subject, predicate)")
    conn.execute("CREATE INDEX claims_object ON claims(object, predicate)")
    conn.commit()
    return conn


def true_at_ids(conn: sqlite3.Connection, valid_at: str, known_at: Optional[str] = None,
                min_status: str = "reported", predicate: Optional[str] = None,
                subject: Optional[str] = None, obj: Optional[str] = None) -> list:
    check_date(valid_at, "valid_at")
    k = normalize_known(known_at)
    allowed = [s for s in STATUSES if RANK[s] >= RANK[min_status]]
    sql = (
        "SELECT id FROM claims WHERE recorded_at <= ? AND (superseded_at IS NULL OR superseded_at > ?) "
        "AND valid_from <= ? AND (valid_to IS NULL OR ? < valid_to) "
        f"AND status IN ({','.join('?' * len(allowed))})"
    )
    args: list = [k, k, valid_at, valid_at, *allowed]
    for column, value in (("predicate", predicate), ("subject", subject), ("object", obj)):
        if value is not None:
            sql += f" AND {column} = ?"
            args.append(value)
    sql += " ORDER BY recorded_at, id"
    return [r[0] for r in conn.execute(sql, args)]
