import { useEffect, useRef } from "react";
import L from "leaflet";
import type { GpsPoint } from "../format";

interface Props {
  points: GpsPoint[];
  /** Índice del punto resaltado (sincronizado con las gráficas). */
  activeIndex: number | null;
}

export default function RouteMap({ points, activeIndex }: Props) {
  const el = useRef<HTMLDivElement>(null);
  const marker = useRef<L.CircleMarker | null>(null);
  const map = useRef<L.Map | null>(null);

  useEffect(() => {
    if (!el.current || points.length === 0) return;
    const m = L.map(el.current, { zoomControl: false, attributionControl: true });
    map.current = m;
    L.control.zoom({ position: "bottomright" }).addTo(m);
    // Teselas públicas de OSM: aceptables para uso personal ligero (ver política de uso).
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: "© OpenStreetMap",
    }).addTo(m);
    const latlngs = points.map((p) => [p.lat, p.lon] as [number, number]);
    const line = L.polyline(latlngs, { color: "#ff5a1f", weight: 4, opacity: 0.95 }).addTo(m);
    L.circleMarker(latlngs[0], { radius: 6, color: "#0b0d10", weight: 2, fillColor: "#3ddc97", fillOpacity: 1 }).addTo(m);
    L.circleMarker(latlngs[latlngs.length - 1], { radius: 6, color: "#0b0d10", weight: 2, fillColor: "#ff4d6d", fillOpacity: 1 }).addTo(m);
    marker.current = L.circleMarker(latlngs[0], { radius: 7, color: "#fff", weight: 3, fillColor: "#ff5a1f", fillOpacity: 1 });
    m.fitBounds(line.getBounds(), { padding: [28, 28] });
    return () => {
      m.remove();
      map.current = null;
      marker.current = null;
    };
  }, [points]);

  useEffect(() => {
    const m = map.current;
    const mk = marker.current;
    if (!m || !mk) return;
    if (activeIndex == null) {
      mk.remove();
    } else {
      const p = points[activeIndex];
      mk.setLatLng([p.lat, p.lon]);
      if (!m.hasLayer(mk)) mk.addTo(m);
    }
  }, [activeIndex, points]);

  return <div ref={el} className="map" />;
}
