export interface RunSummary {
  id: number;
  start_utc: string;
  tz_offset_s: number;
  duration_s: number;
  distance_m: number | null;
  avg_pace_s_per_km: number | null;
  elevation_gain_m: number | null;
  avg_hr: number | null;
  max_hr: number | null;
  source_name: string;
  has_route: boolean;
}

export interface Stream {
  gps?: { t: number[]; lat: number[]; lon: number[]; ele: (number | null)[] };
  hr?: { t: number[]; bpm: number[] };
}

export interface Split {
  km: number;
  time_s: number;
  pace_s_per_km: number;
}

export interface RunDetail extends RunSummary {
  stream: Stream;
  splits: Split[];
}

export interface RunPage {
  total: number;
  page: number;
  page_size: number;
  items: RunSummary[];
}

async function get<T>(url: string): Promise<T> {
  const res = await fetch(url);
  if (!res.ok) throw new Error(res.status === 404 ? "No encontrada" : `Error ${res.status}`);
  return res.json() as Promise<T>;
}

export const fetchRuns = (params: Record<string, string>) => {
  const qs = new URLSearchParams({ page_size: "100", ...params });
  return get<RunPage>(`/api/runs?${qs}`);
};

export const fetchRun = (id: string) => get<RunDetail>(`/api/runs/${id}`);
