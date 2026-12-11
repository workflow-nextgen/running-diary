"""Resumen agregado de un export.zip real. No escribe nada ni imprime ubicaciones.

Uso (desde backend/):  python -m scripts.check_export "ruta\\al\\export.zip"
"""
import sys
import time
from collections import Counter

from src.importer.health_export import read_export


def main(path: str) -> None:
    t0 = time.time()
    runs, summary = read_export(path)
    print(f"Tiempo de lectura: {time.time() - t0:.1f} s")
    print(f"Carreras: {len(runs)}")
    print(f"  con ruta GPS: {sum(1 for r in runs if r.track)}")
    print(f"  con pulso:    {sum(1 for r in runs if r.heart_rate)}")
    print(f"  sin ruta ni pulso: {sum(1 for r in runs if not r.track and not r.heart_rate)}")
    print("Por origen (total / con ruta):")
    total, route = Counter(r.source_name for r in runs), Counter(r.source_name for r in runs if r.track)
    for name, n in total.most_common():
        print(f"  {name}: {n} / {route[name]}")
    if runs:
        starts = sorted(r.start for r in runs)
        print(f"Rango: {starts[0].date()} a {starts[-1].date()}")
        dist = [r.distance_m for r in runs if r.distance_m]
        print(f"Con distancia: {len(dist)}; total {sum(dist) / 1000:.1f} km")
    print(f"UIDs únicos: {len({r.source_uid for r in runs})}")
    print(f"Fallos: {summary.failed}; avisos: {len(summary.errors)}")
    for err in summary.errors[:10]:
        print(f"  - {err}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
