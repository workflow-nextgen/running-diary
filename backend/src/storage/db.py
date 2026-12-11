"""Esquema SQLite y guardado de carreras con deduplicación (spec, sección 6)."""
from __future__ import annotations

import hashlib
import json
import sqlite3
import zlib
from datetime import datetime, timezone

from ..importer.health_export import ImportSummary, Run

METRICS_VERSION = 1
ELEVATION_THRESHOLD_M = 3.0  # umbral para el desnivel acumulado

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    max_hr INTEGER, resting_hr INTEGER, zones_json TEXT,
    weight_kg REAL, units TEXT NOT NULL DEFAULT 'metric'
);
INSERT OR IGNORE INTO settings (id) VALUES (1);

CREATE TABLE IF NOT EXISTS import_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL, file_hash TEXT NOT NULL, created_at TEXT NOT NULL,
    status TEXT NOT NULL, imported INTEGER NOT NULL DEFAULT 0,
    duplicated INTEGER NOT NULL DEFAULT 0, failed INTEGER NOT NULL DEFAULT 0,
    errors_json TEXT NOT NULL DEFAULT '[]'
);

CREATE TABLE IF NOT EXISTS activity (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_uid TEXT NOT NULL UNIQUE,
    import_id INTEGER REFERENCES import_log(id),
    sport TEXT NOT NULL DEFAULT 'run',
    start_utc TEXT NOT NULL, tz_offset_s INTEGER NOT NULL,
    duration_s REAL NOT NULL, moving_s REAL,
    distance_m REAL, elevation_gain_m REAL,
    avg_hr REAL, max_hr REAL,
    source_name TEXT, has_route INTEGER NOT NULL DEFAULT 0,
    metrics_version INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_activity_start ON activity(start_utc DESC);

CREATE TABLE IF NOT EXISTS activity_stream (
    activity_id INTEGER PRIMARY KEY REFERENCES activity(id) ON DELETE CASCADE,
    data BLOB NOT NULL  -- JSON comprimido con zlib
);
"""


def connect(path: str = ":memory:", check_same_thread: bool = True) -> sqlite3.Connection:
    conn = sqlite3.connect(path, check_same_thread=check_same_thread)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)
    return conn


def file_sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def elevation_gain(eles: list[float], threshold: float = ELEVATION_THRESHOLD_M) -> float:
    """Desnivel positivo acumulado, ignorando variaciones menores que el umbral."""
    if not eles:
        return 0.0
    gain, ref = 0.0, eles[0]
    for e in eles[1:]:
        if e - ref >= threshold:
            gain += e - ref
            ref = e
        elif ref - e >= threshold:
            ref = e
    return gain


def _stream_blob(run: Run) -> bytes:
    """Serie por muestra: pulso y ruta, en columnas (tiempos en segundos desde el inicio)."""
    t0 = run.start
    payload = {
        "gps": {
            "t": [round((p.time - t0).total_seconds(), 1) for p in run.track],
            "lat": [p.lat for p in run.track],
            "lon": [p.lon for p in run.track],
            "ele": [p.ele for p in run.track],
        },
        "hr": {
            "t": [round((t - t0).total_seconds(), 1) for t, _ in run.heart_rate],
            "bpm": [v for _, v in run.heart_rate],
        },
    }
    return zlib.compress(json.dumps(payload, separators=(",", ":")).encode())


def load_stream(conn: sqlite3.Connection, activity_id: int) -> dict:
    row = conn.execute(
        "SELECT data FROM activity_stream WHERE activity_id = ?", (activity_id,)
    ).fetchone()
    return json.loads(zlib.decompress(row["data"])) if row else {}


def save_runs(
    conn: sqlite3.Connection, runs: list[Run], source: str, file_hash: str,
    summary: ImportSummary | None = None,
) -> ImportSummary:
    """Guarda las carreras nuevas; las ya existentes (mismo ``source_uid``) se cuentan como duplicadas."""
    summary = summary or ImportSummary()
    cur = conn.execute(
        "INSERT INTO import_log (source, file_hash, created_at, status) VALUES (?,?,?,'running')",
        (source, file_hash, datetime.now(timezone.utc).isoformat()),
    )
    import_id = cur.lastrowid
    for run in runs:
        if conn.execute("SELECT 1 FROM activity WHERE source_uid = ?", (run.source_uid,)).fetchone():
            summary.duplicated += 1
            continue
        try:
            hrs = [v for _, v in run.heart_rate]
            eles = [p.ele for p in run.track if p.ele is not None]
            with conn:  # transacción por carrera: un fallo no afecta al resto
                aid = conn.execute(
                    """INSERT INTO activity (source_uid, import_id, start_utc, tz_offset_s,
                       duration_s, distance_m, elevation_gain_m, avg_hr, max_hr,
                       source_name, has_route, metrics_version)
                       VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (run.source_uid, import_id, run.start.isoformat(), run.tz_offset_s,
                     run.duration_s, run.distance_m, elevation_gain(eles) if eles else None,
                     sum(hrs) / len(hrs) if hrs else None, max(hrs) if hrs else None,
                     run.source_name, int(bool(run.track)), METRICS_VERSION),
                ).lastrowid
                conn.execute(
                    "INSERT INTO activity_stream (activity_id, data) VALUES (?,?)",
                    (aid, _stream_blob(run)),
                )
            summary.imported += 1
        except sqlite3.Error as exc:
            summary.failed += 1
            summary.errors.append(f"{run.source_uid}: {exc}")
    with conn:
        conn.execute(
            "UPDATE import_log SET status=?, imported=?, duplicated=?, failed=?, errors_json=? WHERE id=?",
            ("done" if not summary.failed else "partial", summary.imported, summary.duplicated,
             summary.failed, json.dumps(summary.errors), import_id),
        )
    return summary
