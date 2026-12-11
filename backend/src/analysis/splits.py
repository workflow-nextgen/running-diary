"""Parciales por kilómetro a partir de la serie GPS."""
from __future__ import annotations

from math import asin, cos, radians, sin, sqrt


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    dlat, dlon = radians(lat2 - lat1), radians(lon2 - lon1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
    return 2 * 6371000.0 * asin(sqrt(a))


def km_splits(t: list[float], lat: list[float], lon: list[float]) -> list[dict]:
    """Un parcial por kilómetro completo, con interpolación del instante de cruce.

    ``t`` son segundos desde el inicio. El último tramo incompleto no genera parcial.
    """
    splits: list[dict] = []
    cum, next_km, last_cross_t = 0.0, 1000.0, t[0] if t else 0.0
    for i in range(1, len(t)):
        seg = haversine_m(lat[i - 1], lon[i - 1], lat[i], lon[i])
        while seg > 0 and cum + seg >= next_km:
            frac = (next_km - cum) / seg
            cross_t = t[i - 1] + frac * (t[i] - t[i - 1])
            pace = cross_t - last_cross_t
            splits.append({"km": len(splits) + 1, "time_s": round(pace, 1), "pace_s_per_km": round(pace, 1)})
            last_cross_t, next_km = cross_t, next_km + 1000.0
        cum += seg
    return splits
