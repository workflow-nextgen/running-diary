"""API de solo lectura: lista y detalle de carreras (HU-2, HU-3).

Arranque (desde backend/):  uvicorn src.api.app:app --reload
Base de datos: variable RUNNING_DB, por defecto ../data/running.sqlite
"""
from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Iterator

from fastapi import Depends, FastAPI, HTTPException, Query

from ..analysis.splits import km_splits
from ..storage.db import connect, load_stream

DEFAULT_DB = Path(__file__).resolve().parents[3] / "data" / "running.sqlite"

app = FastAPI(title="Running Diary")


def get_db() -> Iterator[sqlite3.Connection]:
    conn = connect(os.environ.get("RUNNING_DB", str(DEFAULT_DB)))
    try:
        yield conn
    finally:
        conn.close()


def _summary(row: sqlite3.Row) -> dict:
    dist, dur = row["distance_m"], row["duration_s"]
    return {
        "id": row["id"],
        "start_utc": row["start_utc"],
        "tz_offset_s": row["tz_offset_s"],
        "duration_s": dur,
        "distance_m": dist,
        "avg_pace_s_per_km": round(dur / (dist / 1000), 1) if dist else None,
        "elevation_gain_m": row["elevation_gain_m"],
        "avg_hr": row["avg_hr"],
        "max_hr": row["max_hr"],
        "source_name": row["source_name"],
        "has_route": bool(row["has_route"]),
    }


@app.get("/api/runs")
def list_runs(
    date_from: str | None = Query(None, description="YYYY-MM-DD, inclusive"),
    date_to: str | None = Query(None, description="YYYY-MM-DD, inclusive"),
    min_km: float | None = Query(None, ge=0),
    max_km: float | None = Query(None, ge=0),
    source: str | None = Query(None, description="Texto contenido en el origen"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: sqlite3.Connection = Depends(get_db),
) -> dict:
    where, args = [], []
    if date_from:
        where.append("start_utc >= ?")
        args.append(date_from)
    if date_to:
        where.append("start_utc < date(?, '+1 day')")
        args.append(date_to)
    if min_km is not None:
        where.append("distance_m >= ?")
        args.append(min_km * 1000)
    if max_km is not None:
        where.append("distance_m <= ?")
        args.append(max_km * 1000)
    if source:
        where.append("source_name LIKE ?")
        args.append(f"%{source}%")
    clause = f"WHERE {' AND '.join(where)}" if where else ""
    total = db.execute(f"SELECT COUNT(*) FROM activity {clause}", args).fetchone()[0]
    rows = db.execute(
        f"SELECT * FROM activity {clause} ORDER BY start_utc DESC LIMIT ? OFFSET ?",
        [*args, page_size, (page - 1) * page_size],
    ).fetchall()
    return {"total": total, "page": page, "page_size": page_size, "items": [_summary(r) for r in rows]}


@app.get("/api/runs/{run_id}")
def run_detail(run_id: int, db: sqlite3.Connection = Depends(get_db)) -> dict:
    row = db.execute("SELECT * FROM activity WHERE id = ?", (run_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Carrera no encontrada")
    stream = load_stream(db, run_id)
    gps = stream.get("gps", {})
    splits = km_splits(gps["t"], gps["lat"], gps["lon"]) if gps.get("t") else []
    return {**_summary(row), "stream": stream, "splits": splits}
