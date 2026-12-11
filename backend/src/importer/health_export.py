"""Importador del ``export.zip`` de Apple Health (HU-1).

Reglas (ver docs/ESPECIFICACION.md, sección 4):
- El XML principal se localiza por extensión y tamaño, no por nombre.
- ``export_cda.xml`` se ignora.
- Las rutas se buscan por nombre de fichero (la referencia lleva barra inicial).
- El pulso no va en el GPX: se cruza por ventana de tiempo con los ``Record``.
- Todo en streaming, en dos pasadas, para no cargar ~700 MB en memoria.
"""
from __future__ import annotations

import bisect
import hashlib
import zipfile
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import IO, Iterator
from xml.etree.ElementTree import ParseError, iterparse

from .gpx import TrackPoint, iter_trackpoints

RUNNING = "HKWorkoutActivityTypeRunning"
HEART_RATE = "HKQuantityTypeIdentifierHeartRate"
DISTANCE = "HKQuantityTypeIdentifierDistanceWalkingRunning"


class ImportError_(Exception):
    """Error claro de importación (fichero corrupto o sin XML principal)."""


@dataclass
class Run:
    source_uid: str
    start: datetime  # UTC
    end: datetime  # UTC
    tz_offset_s: int
    duration_s: float
    distance_m: float | None
    source_name: str
    route_filename: str | None = None
    track: list[TrackPoint] = field(default_factory=list)
    heart_rate: list[tuple[datetime, float]] = field(default_factory=list)


@dataclass
class ImportSummary:
    imported: int = 0
    duplicated: int = 0
    failed: int = 0
    errors: list[str] = field(default_factory=list)


def parse_health_date(text: str) -> datetime:
    """``2026-01-01 10:00:00 +0100`` -> datetime con zona."""
    return datetime.strptime(text, "%Y-%m-%d %H:%M:%S %z")


def make_source_uid(start_utc: datetime, duration_s: float) -> str:
    raw = f"{start_utc.isoformat()}|{round(duration_s)}"
    return hashlib.sha1(raw.encode()).hexdigest()


def find_main_xml(zf: zipfile.ZipFile) -> zipfile.ZipInfo:
    """El mayor ``.xml`` que no sea el clínico (``export_cda``)."""
    candidates = [
        i for i in zf.infolist()
        if i.filename.lower().endswith(".xml") and "cda" not in i.filename.lower()
    ]
    if not candidates:
        raise ImportError_("El ZIP no contiene el XML principal de Apple Health.")
    return max(candidates, key=lambda i: i.file_size)


def _to_meters(value: float, unit: str) -> float:
    return {"km": 1000.0, "mi": 1609.344, "m": 1.0}.get(unit, 1.0) * value


def _workout_distance(elem) -> float | None:
    for stat in elem.iter("WorkoutStatistics"):
        if stat.get("type") == DISTANCE and stat.get("sum"):
            return _to_meters(float(stat.get("sum")), stat.get("unit", "m"))
    if elem.get("totalDistance"):  # formato antiguo
        return _to_meters(float(elem.get("totalDistance")), elem.get("totalDistanceUnit", "km"))
    return None


def _route_filename(elem) -> str | None:
    for ref in elem.iter("FileReference"):
        path = ref.get("path")
        if path:
            return path.replace("\\", "/").rsplit("/", 1)[-1]
    return None


def _scan_workouts(stream: IO[bytes]) -> Iterator[Run]:
    for _, elem in iterparse(stream, events=("end",)):
        if elem.tag != "Workout":
            if elem.tag == "Record":
                elem.clear()
            continue
        if elem.get("workoutActivityType") == RUNNING:
            start = parse_health_date(elem.get("startDate"))
            end = parse_health_date(elem.get("endDate"))
            dur = (end - start).total_seconds()
            yield Run(
                source_uid=make_source_uid(start.astimezone(timezone.utc), dur),
                start=start.astimezone(timezone.utc),
                end=end.astimezone(timezone.utc),
                tz_offset_s=int(start.utcoffset().total_seconds()),
                duration_s=dur,
                distance_m=_workout_distance(elem),
                source_name=elem.get("sourceName", ""),
                route_filename=_route_filename(elem),
            )
        elem.clear()


def _attach_heart_rate(stream: IO[bytes], runs: list[Run]) -> None:
    """Segunda pasada: asigna cada muestra de pulso a la carrera cuya ventana la contiene."""
    ordered = sorted(runs, key=lambda r: r.start)
    starts = [r.start for r in ordered]
    for _, elem in iterparse(stream, events=("end",)):
        if elem.tag == "Record" and elem.get("type") == HEART_RATE:
            t = parse_health_date(elem.get("startDate")).astimezone(timezone.utc)
            idx = bisect.bisect_right(starts, t) - 1
            if idx >= 0 and t <= ordered[idx].end:
                ordered[idx].heart_rate.append((t, float(elem.get("value"))))
        if elem.tag in ("Record", "Workout"):
            elem.clear()


def read_export(zip_path: str) -> tuple[list[Run], ImportSummary]:
    """Lee el ZIP y devuelve las carreras con ruta y pulso, más un resumen de fallos."""
    summary = ImportSummary()
    try:
        zf = zipfile.ZipFile(zip_path)
    except (zipfile.BadZipFile, OSError) as exc:
        raise ImportError_(f"No se puede abrir el ZIP: {exc}") from exc
    with zf:
        main = find_main_xml(zf)
        routes = {n.rsplit("/", 1)[-1]: n for n in zf.namelist() if n.lower().endswith(".gpx")}
        try:
            with zf.open(main) as fh:
                runs = list(_scan_workouts(fh))
            if runs:
                with zf.open(main) as fh:
                    _attach_heart_rate(fh, runs)
        except ParseError as exc:
            raise ImportError_(f"XML principal corrupto: {exc}") from exc

        for run in runs:
            if not run.route_filename:
                continue
            member = routes.get(run.route_filename)
            if member is None:
                summary.errors.append(f"Ruta no encontrada: {run.route_filename}")
                continue
            try:
                with zf.open(member) as fh:
                    run.track = list(iter_trackpoints(fh))
            except ParseError as exc:
                summary.failed += 1
                summary.errors.append(f"GPX corrupto {run.route_filename}: {exc}")
    return runs, summary
