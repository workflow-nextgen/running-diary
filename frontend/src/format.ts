import type { RunSummary, Stream } from "./api";

export const km = (m: number | null) => (m == null ? "—" : (m / 1000).toFixed(2));

export function pace(secPerKm: number | null): string {
  if (!secPerKm || !isFinite(secPerKm)) return "—";
  const s = Math.round(secPerKm);
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}

export function duration(sec: number): string {
  const s = Math.round(sec);
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const r = s % 60;
  return h > 0
    ? `${h}:${String(m).padStart(2, "0")}:${String(r).padStart(2, "0")}`
    : `${m}:${String(r).padStart(2, "0")}`;
}

/** Fecha local de la carrera (usa su propia zona horaria, no la del navegador). */
export function localDate(r: Pick<RunSummary, "start_utc" | "tz_offset_s">): Date {
  return new Date(new Date(r.start_utc).getTime() + r.tz_offset_s * 1000);
}

export function dateLabel(r: Pick<RunSummary, "start_utc" | "tz_offset_s">, long = false): string {
  return localDate(r).toLocaleDateString("es-ES", {
    timeZone: "UTC",
    weekday: long ? "long" : undefined,
    day: "numeric",
    month: long ? "long" : "short",
    year: "numeric",
  });
}

export function timeLabel(r: Pick<RunSummary, "start_utc" | "tz_offset_s">): string {
  return localDate(r).toLocaleTimeString("es-ES", { timeZone: "UTC", hour: "2-digit", minute: "2-digit" });
}

export function dayPart(r: Pick<RunSummary, "start_utc" | "tz_offset_s">): string {
  const h = localDate(r).getUTCHours();
  if (h < 6) return "Carrera de madrugada";
  if (h < 12) return "Carrera de mañana";
  if (h < 15) return "Carrera de mediodía";
  if (h < 21) return "Carrera de tarde";
  return "Carrera nocturna";
}

// --- Series para las gráficas, todas sobre el eje de tiempo (segundos) ---

function haversine(a: [number, number], b: [number, number]): number {
  const rad = Math.PI / 180;
  const dLat = (b[0] - a[0]) * rad;
  const dLon = (b[1] - a[1]) * rad;
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(a[0] * rad) * Math.cos(b[0] * rad) * Math.sin(dLon / 2) ** 2;
  return 2 * 6371000 * Math.asin(Math.sqrt(h));
}

export interface GpsPoint {
  t: number;
  lat: number;
  lon: number;
  ele: number | null;
  /** Ritmo suavizado en min/km (null si parado o ruido). */
  pace: number | null;
}

export function gpsSeries(stream: Stream, window = 6): GpsPoint[] {
  const g = stream.gps;
  if (!g || g.t.length < 2) return [];
  const cum = [0];
  for (let i = 1; i < g.t.length; i++) {
    cum.push(cum[i - 1] + haversine([g.lat[i - 1], g.lon[i - 1]], [g.lat[i], g.lon[i]]));
  }
  return g.t.map((t, i) => {
    const a = Math.max(0, i - window);
    const b = Math.min(g.t.length - 1, i + window);
    const dd = cum[b] - cum[a];
    const dt = g.t[b] - g.t[a];
    const p = dd > 5 ? dt / dd / 60 * 1000 : null; // min/km
    return { t, lat: g.lat[i], lon: g.lon[i], ele: g.ele[i], pace: p && p > 2 && p < 15 ? p : null };
  });
}

export function nearestIndex(ts: number[], t: number): number {
  let lo = 0;
  let hi = ts.length - 1;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (ts[mid] < t) lo = mid + 1;
    else hi = mid;
  }
  return lo > 0 && Math.abs(ts[lo - 1] - t) < Math.abs(ts[lo] - t) ? lo - 1 : lo;
}

export const minLabel = (sec: number) => `${Math.round(sec / 60)}′`;
