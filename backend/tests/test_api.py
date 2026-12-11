"""Tests de la API con una base en memoria y datos sintéticos."""
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from src.analysis.splits import km_splits
from src.api.app import app, get_db
from src.importer.gpx import TrackPoint
from src.importer.health_export import Run
from src.storage.db import connect, save_runs

T0 = datetime(2026, 1, 1, 9, 0, tzinfo=timezone.utc)
DEG_PER_100M = 100 / 111195  # ~100 m de latitud


def _run(uid, day, km=2.0, route=True):
    start = T0 + timedelta(days=day)
    # 1 punto cada 100 m, a 5 min/km => 30 s por punto
    n = int(km * 10) + 1
    track = [TrackPoint(start + timedelta(seconds=30 * i), 40 + i * DEG_PER_100M, -3.0, 600.0)
             for i in range(n)] if route else []
    hr = [(start + timedelta(seconds=30 * i), 150) for i in range(n)]
    return Run(uid, start, start + timedelta(seconds=30 * (n - 1)), 3600,
               30.0 * (n - 1), km * 1000, "Apple Watch", "r.gpx" if route else None, track, hr)


@pytest.fixture()
def client():
    conn = connect(check_same_thread=False)
    save_runs(conn, [_run("a", 0, 2.0), _run("b", 10, 5.5), _run("c", 20, 1.0, route=False)], "t", "h")
    app.dependency_overrides[get_db] = lambda: conn
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_list_is_newest_first_and_paginated(client):
    body = client.get("/api/runs", params={"page_size": 2}).json()
    assert body["total"] == 3 and len(body["items"]) == 2
    assert body["items"][0]["start_utc"] > body["items"][1]["start_utc"]
    assert len(client.get("/api/runs", params={"page_size": 2, "page": 2}).json()["items"]) == 1


def test_filters(client):
    assert client.get("/api/runs", params={"min_km": 3}).json()["total"] == 1
    assert client.get("/api/runs", params={"max_km": 2}).json()["total"] == 2
    assert client.get("/api/runs", params={"date_from": "2026-01-05", "date_to": "2026-01-11"}).json()["total"] == 1
    assert client.get("/api/runs", params={"date_to": "2026-01-01"}).json()["total"] == 1  # inclusivo


def test_detail_has_splits_and_stream(client):
    rid = client.get("/api/runs", params={"min_km": 3}).json()["items"][0]["id"]
    d = client.get(f"/api/runs/{rid}").json()
    assert len(d["splits"]) == 5  # 5,5 km sintéticos: 5 parciales completos
    assert all(abs(s["pace_s_per_km"] - 300) < 5 for s in d["splits"])
    assert d["avg_pace_s_per_km"] == pytest.approx(300, abs=1)
    assert len(d["stream"]["hr"]["bpm"]) > 0


def test_run_without_route_has_no_map_and_no_error(client):
    items = client.get("/api/runs", params={"max_km": 1}).json()["items"]
    d = client.get(f"/api/runs/{items[0]['id']}").json()
    assert d["has_route"] is False and d["splits"] == []


def test_unknown_run_is_404(client):
    assert client.get("/api/runs/9999").status_code == 404


def test_km_splits_basic():
    t = [i * 30.0 for i in range(46)]  # 4,5 km a 5 min/km
    lat = [40 + i * DEG_PER_100M for i in range(46)]
    assert len(km_splits(t, lat, [-3.0] * 46)) == 4
