"""Tests del importador con un export SINTÉTICO (nunca datos reales)."""
import zipfile

import pytest

from src.importer.health_export import ImportError_, find_main_xml, read_export

MAIN_XML = """<?xml version="1.0" encoding="UTF-8"?>
<HealthData locale="es_ES">
 <Record type="HKQuantityTypeIdentifierHeartRate" startDate="2026-01-01 09:59:00 +0100" value="60"/>
 <Record type="HKQuantityTypeIdentifierHeartRate" startDate="2026-01-01 10:00:30 +0100" value="140"/>
 <Record type="HKQuantityTypeIdentifierHeartRate" startDate="2026-01-01 10:05:00 +0100" value="160"/>
 <Record type="HKQuantityTypeIdentifierHeartRate" startDate="2026-01-01 12:00:00 +0100" value="70"/>
 <Workout workoutActivityType="HKWorkoutActivityTypeRunning" sourceName="Apple Watch"
          startDate="2026-01-01 10:00:00 +0100" endDate="2026-01-01 10:10:00 +0100">
  <WorkoutStatistics type="HKQuantityTypeIdentifierDistanceWalkingRunning" sum="2" unit="km"/>
  <WorkoutRoute><FileReference path="/workout-routes/route_a.gpx"/></WorkoutRoute>
 </Workout>
 <Workout workoutActivityType="HKWorkoutActivityTypeRunning" sourceName="Nike Run Club"
          startDate="2026-01-02 10:00:00 +0100" endDate="2026-01-02 10:30:00 +0100"/>
 <Workout workoutActivityType="HKWorkoutActivityTypeTraditionalStrengthTraining"
          startDate="2026-01-03 10:00:00 +0100" endDate="2026-01-03 11:00:00 +0100"/>
</HealthData>"""

GPX = """<?xml version="1.0"?>
<gpx xmlns="http://www.topografix.com/GPX/1/1"><trk><trkseg>
 <trkpt lat="40.0" lon="-3.0"><ele>600</ele><time>2026-01-01T09:00:00Z</time></trkpt>
 <trkpt lat="40.001" lon="-3.0"><ele>601</ele><time>2026-01-01T09:01:00Z</time></trkpt>
</trkseg></trk></gpx>"""


def _make_zip(path, main=MAIN_XML, gpx=GPX):
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("apple_health_export/exportaci�n.xml", main)  # nombre mal codificado
        zf.writestr("apple_health_export/export_cda.xml", "<ClinicalDocument/>")
        zf.writestr("apple_health_export/workout-routes/route_a.gpx", gpx)
    return str(path)


def test_imports_only_runs_with_route_and_heart_rate(tmp_path):
    runs, summary = read_export(_make_zip(tmp_path / "e.zip"))
    assert len(runs) == 2  # la fuerza se ignora
    watch = next(r for r in runs if r.source_name == "Apple Watch")
    assert watch.distance_m == 2000
    assert len(watch.track) == 2
    assert [v for _, v in watch.heart_rate] == [140, 160]  # solo dentro de la ventana
    assert summary.failed == 0


def test_run_without_route_is_imported(tmp_path):
    runs, _ = read_export(_make_zip(tmp_path / "e.zip"))
    nike = next(r for r in runs if r.source_name == "Nike Run Club")
    assert nike.track == [] and nike.heart_rate == []


def test_source_uid_is_stable_for_dedup(tmp_path):
    a, _ = read_export(_make_zip(tmp_path / "a.zip"))
    b, _ = read_export(_make_zip(tmp_path / "b.zip"))
    assert {r.source_uid for r in a} == {r.source_uid for r in b}


def test_main_xml_chosen_by_size_not_name(tmp_path):
    with zipfile.ZipFile(_make_zip(tmp_path / "e.zip")) as zf:
        assert find_main_xml(zf).file_size == len(MAIN_XML.encode())


def test_corrupt_zip_gives_clear_error(tmp_path):
    bad = tmp_path / "bad.zip"
    bad.write_bytes(b"no es un zip")
    with pytest.raises(ImportError_):
        read_export(str(bad))


def test_corrupt_xml_gives_clear_error(tmp_path):
    with pytest.raises(ImportError_):
        read_export(_make_zip(tmp_path / "e.zip", main="<HealthData><Workout"))
