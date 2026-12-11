import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { fetchRuns, type RunPage } from "../api";
import { dateLabel, dayPart, duration, km, pace, timeLabel } from "../format";

const DISTANCES = [
  { label: "Todas", min: "", max: "" },
  { label: "< 5 km", min: "", max: "5" },
  { label: "5–10 km", min: "5", max: "10" },
  { label: "> 10 km", min: "10", max: "" },
];

export default function RunList() {
  const [dist, setDist] = useState(0);
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [data, setData] = useState<RunPage | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    const p: Record<string, string> = {};
    if (DISTANCES[dist].min) p.min_km = DISTANCES[dist].min;
    if (DISTANCES[dist].max) p.max_km = DISTANCES[dist].max;
    if (from) p.date_from = from;
    if (to) p.date_to = to;
    setError("");
    fetchRuns(p).then(setData).catch((e: Error) => setError(e.message));
  }, [dist, from, to]);

  const stats = useMemo(() => {
    const items = data?.items ?? [];
    const meters = items.reduce((a, r) => a + (r.distance_m ?? 0), 0);
    const secs = items.reduce((a, r) => a + r.duration_s, 0);
    return { meters, secs, avg: meters ? secs / (meters / 1000) : null };
  }, [data]);

  return (
    <>
      <section className="hero">
        <div>
          <p className="eyebrow">Tu histórico</p>
          <h1>{data ? (stats.meters / 1000).toFixed(1) : "—"}<small> km</small></h1>
        </div>
        <div className="hero-stats">
          <Stat label="Carreras" value={data ? String(data.total) : "—"} />
          <Stat label="Tiempo" value={data ? duration(stats.secs) : "—"} />
          <Stat label="Ritmo medio" value={data ? pace(stats.avg) : "—"} unit="/km" />
        </div>
      </section>

      <section className="filters">
        <div className="chips">
          {DISTANCES.map((d, i) => (
            <button key={d.label} className={`chip ${i === dist ? "on" : ""}`} onClick={() => setDist(i)}>
              {d.label}
            </button>
          ))}
        </div>
        <div className="dates">
          <input type="date" value={from} onChange={(e) => setFrom(e.target.value)} aria-label="Desde" />
          <span className="muted">→</span>
          <input type="date" value={to} onChange={(e) => setTo(e.target.value)} aria-label="Hasta" />
        </div>
      </section>

      {error && <p className="error">No se pudo cargar: {error}. ¿Está arrancado el backend?</p>}
      {data && data.items.length === 0 && <p className="muted">No hay carreras con estos filtros.</p>}

      <ul className="runs">
        {data?.items.map((r) => (
          <li key={r.id}>
            <Link to={`/runs/${r.id}`} className="card run">
              <div className="run-head">
                <div>
                  <strong>{dayPart(r)}</strong>
                  <span className="muted">{dateLabel(r)} · {timeLabel(r)}</span>
                </div>
                {!r.has_route && <span className="tag">Sin mapa</span>}
              </div>
              <div className="run-metrics">
                <Stat label="Distancia" value={km(r.distance_m)} unit="km" big />
                <Stat label="Ritmo" value={pace(r.avg_pace_s_per_km)} unit="/km" />
                <Stat label="Tiempo" value={duration(r.duration_s)} />
                <Stat label="Pulso" value={r.avg_hr ? String(Math.round(r.avg_hr)) : "—"} unit="ppm" />
              </div>
            </Link>
          </li>
        ))}
      </ul>
    </>
  );
}

export function Stat({ label, value, unit, big }: { label: string; value: string; unit?: string; big?: boolean }) {
  return (
    <div className={`stat ${big ? "big" : ""}`}>
      <span className="stat-label">{label}</span>
      <span className="stat-value">{value}{unit && <small> {unit}</small>}</span>
    </div>
  );
}
