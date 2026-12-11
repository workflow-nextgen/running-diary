"""Tests de almacenamiento con datos sintéticos."""
from datetime import datetime, timedelta, timezone

from src.importer.gpx import TrackPoint
from src.importer.health_export import Run
from src.storage.db import connect, elevation_gain, load_stream, save_runs

T0 = datetime(2026, 1, 1, 9, 0, tzinfo=timezone.utc)


def _run(uid="u1", with_route=True):
    track = [TrackPoint(T0 + timedelta(seconds=10 * i), 40 + i * 1e-4, -3.0, 600 + i * 5)
             for i in range(5)] if with_route else []
    hr = [(T0 + timedelta(seconds=10 * i), 140 + i * 10) for i in range(5)]
    return Run(uid, T0, T0 + timedelta(minutes=10), 3600, 600.0, 2000.0, "Apple Watch",
               "r.gpx" if with_route else None, track, hr if with_route else [])


def test_save_and_summary():
    conn = connect()
    s = save_runs(conn, [_run("a"), _run("b", with_route=False)], "health", "h1")
    assert (s.imported, s.duplicated, s.failed) == (2, 0, 0)
    row = conn.execute("SELECT * FROM activity WHERE source_uid='a'").fetchone()
    assert row["avg_hr"] == 160 and row["max_hr"] == 180 and row["has_route"] == 1
    assert conn.execute("SELECT has_route FROM activity WHERE source_uid='b'").fetchone()[0] == 0


def test_reimport_creates_no_duplicates():
    conn = connect()
    save_runs(conn, [_run("a")], "health", "h1")
    s = save_runs(conn, [_run("a")], "health", "h1")
    assert (s.imported, s.duplicated) == (0, 1)
    assert conn.execute("SELECT COUNT(*) FROM activity").fetchone()[0] == 1


def test_stream_roundtrip():
    conn = connect()
    save_runs(conn, [_run("a")], "health", "h1")
    aid = conn.execute("SELECT id FROM activity").fetchone()[0]
    stream = load_stream(conn, aid)
    assert len(stream["gps"]["lat"]) == 5 and stream["hr"]["bpm"][0] == 140


def test_elevation_gain_ignores_noise():
    assert elevation_gain([100, 101, 100, 102, 100]) == 0
    assert elevation_gain([100, 105, 110, 104]) == 10
