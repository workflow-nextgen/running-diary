"""Importa un export.zip de Apple Health en la base SQLite local.

Uso (desde backend/):  python -m scripts.import_export "ruta\\al\\export.zip" [ruta\\a\\running.sqlite]
La base por defecto es ../data/running.sqlite (data/ está fuera del repo).
"""
import sys
from pathlib import Path

from src.importer.health_export import ImportError_, read_export
from src.storage.db import connect, file_sha256, save_runs

DEFAULT_DB = Path(__file__).resolve().parents[2] / "data" / "running.sqlite"


def main(zip_path: str, db_path: Path = DEFAULT_DB) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        runs, summary = read_export(zip_path)
    except ImportError_ as exc:
        sys.exit(f"Error de importación: {exc}")
    conn = connect(str(db_path))
    summary = save_runs(conn, runs, "apple_health", file_sha256(zip_path), summary)
    print(f"Importadas: {summary.imported}; duplicadas: {summary.duplicated}; fallidas: {summary.failed}")
    for err in summary.errors[:10]:
        print(f"  - {err}")
    print(f"Base de datos: {db_path}")


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    main(sys.argv[1], Path(sys.argv[2]) if len(sys.argv) == 3 else DEFAULT_DB)
