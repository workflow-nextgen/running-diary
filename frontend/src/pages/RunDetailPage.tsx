import { useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { fetchRun, type RunDetail } from "../api";
import { dateLabel, dayPart, duration, gpsSeries, km, nearestIndex, pace, timeLabel } from "../format";
import RouteMap from "../components/RouteMap";
import MetricChart from "../components/Charts";
import { Stat } from "./RunList";

const paceLabel = (v: number) => pace(v * 60);

export default function RunDetailPage() {
  const { id = "" } = useParams();
  const [run, setRun] = useState<RunDetail | null>(null);
  const [error, setError] = useState("");
  const [hoverT, setHoverT] = useState<number | null>(null);

  useEffect(() => {
    setRun(null);
    setError("");
    fetchRun(id).then(setRun).catch((e: Error) => setError(e.message));
  }, [id]);

  const gps = useMemo(() => (run ? gpsSeries(run.stream) : []), [run]);
  const hr = useMemo(
    () => (run?.stream.hr ? run.stream.hr.t.map((t, i) => ({ t, bpm: run.stream.hr!.bpm[i] })) : []),
    [run],
  );
  const activeIndex = useMemo(
    () => (hoverT != null && gps.length ? nearestIndex(gps.map((p) => p.t), hoverT) : null),
    [hoverT, gps],
  );

  if (error) return <p className="error">{error}. <Link to="/">Volver</Link></p>;
  if (!run) return <p className="muted">Cargando…</p>;

  const slowest = Math.max(...run.splits.map((s) => s.pace_s_per_km), 1);
  const fastest = Math.min(...run.splits.map((s) => s.pace_s_per_km), slowest);

  return (
    <>
      <Link to="/" className="back">← Todas las carreras</Link>
      <h1 className="title">{dayPart(run)}</h1>
      <p className="muted">{dateLabel(run, true)} · {timeLabel(run)} · {run.source_name}</p>

      <section className="tiles">
        <Stat label="Distancia" value={km(run.distance_m)} unit="km" big />
        <Stat label="Tiempo" value={duration(run.duration_s)} big />
        <Stat label="Ritmo medio" value={pace(run.avg_pace_s_per_km)} unit="/km" big />
        <Stat label="Desnivel +" value={run.elevation_gain_m != null ? String(Math.round(run.elevation_gain_m)) : "—"} unit="m" />
        <Stat label="Pulso medio" value={run.avg_hr ? String(Math.round(run.avg_hr)) : "—"} unit="ppm" />
        <Stat label="Pulso máx." value={run.max_hr ? String(Math.round(run.max_hr)) : "—"} unit="ppm" />
      </section>

      <div className={`detail-grid ${gps.length ? "" : "no-map"}`}>
        {gps.length > 0 && (
          <div className="card map-card">
            <RouteMap points={gps} activeIndex={activeIndex} />
          </div>
        )}
        <div className="charts">
          {gps.length > 0 && (
            <>
              <MetricChart title="Ritmo" data={gps} yKey="pace" color="#ff5a1f" unit="/km" reversed
                           format={paceLabel} domain={["dataMin", "dataMax"]} onHover={setHoverT} />
              <MetricChart title="Altitud" data={gps} yKey="ele" color="#4cc9f0" unit="m" onHover={setHoverT} />
            </>
          )}
          {hr.length > 0 ? (
            <MetricChart title="Pulso" data={hr} yKey="bpm" color="#ff4d6d" unit="ppm" onHover={setHoverT} />
          ) : (
            <p className="muted">Esta carrera no tiene datos de pulso.</p>
          )}
          {gps.length === 0 && <p className="muted">Carrera sin ruta GPS (por ejemplo, en cinta): no hay mapa.</p>}
        </div>
      </div>

      {run.splits.length > 0 && (
        <section className="card">
          <h3>Parciales por kilómetro</h3>
          <table className="splits">
            <tbody>
              {run.splits.map((s) => {
                const rel = slowest === fastest ? 1 : 1 - (s.pace_s_per_km - fastest) / (slowest - fastest) * 0.7;
                return (
                  <tr key={s.km} className={s.pace_s_per_km === fastest ? "best" : ""}>
                    <td className="km">{s.km}</td>
                    <td className="pace">{pace(s.pace_s_per_km)}</td>
                    <td className="bar"><span style={{ width: `${Math.round(rel * 100)}%` }} /></td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </section>
      )}
    </>
  );
}
