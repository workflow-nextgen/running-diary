"""Lectura en streaming de ficheros GPX de rutas de entrenamiento."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import IO, Iterator
from xml.etree.ElementTree import iterparse


@dataclass(frozen=True)
class TrackPoint:
    time: datetime
    lat: float
    lon: float
    ele: float | None


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def parse_iso_z(text: str) -> datetime:
    """Parsea fechas ISO 8601 de GPX (``2026-01-01T10:00:00Z``) a datetime con zona."""
    return datetime.fromisoformat(text.strip().replace("Z", "+00:00"))


def iter_trackpoints(stream: IO[bytes]) -> Iterator[TrackPoint]:
    """Devuelve los puntos ``trkpt`` sin cargar el XML entero en memoria."""
    for _, elem in iterparse(stream, events=("end",)):
        if _local(elem.tag) != "trkpt":
            continue
        ele = time = None
        for child in elem:
            name = _local(child.tag)
            if name == "ele" and child.text:
                ele = float(child.text)
            elif name == "time" and child.text:
                time = parse_iso_z(child.text)
        if time is not None:
            yield TrackPoint(time, float(elem.attrib["lat"]), float(elem.attrib["lon"]), ele)
        elem.clear()
