import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { minLabel } from "../format";

interface Props {
  title: string;
  data: object[];
  yKey: string;
  color: string;
  unit: string;
  /** Eje Y invertido (ritmo: más rápido arriba). */
  reversed?: boolean;
  format?: (v: number) => string;
  /** Rango Y; "auto" recorta alrededor de los datos. */
  domain?: [number | "auto" | "dataMin" | "dataMax", number | "auto" | "dataMin" | "dataMax"];
  onHover: (t: number | null) => void;
}

export default function MetricChart({ title, data, yKey, color, unit, reversed, format, domain, onHover }: Props) {
  const fmt = format ?? ((v: number) => String(Math.round(v)));
  const gid = `g-${yKey}`;
  return (
    <section className="card chart">
      <h3>{title}</h3>
      <ResponsiveContainer width="100%" height={150}>
        <AreaChart
          data={data}
          margin={{ top: 6, right: 8, left: 0, bottom: 0 }}
          onMouseMove={(s) => onHover(typeof s?.activeLabel === "number" ? s.activeLabel : null)}
          onMouseLeave={() => onHover(null)}
        >
          <defs>
            <linearGradient id={gid} x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor={color} stopOpacity={0.45} />
              <stop offset="100%" stopColor={color} stopOpacity={0.02} />
            </linearGradient>
          </defs>
          <CartesianGrid stroke="#ffffff10" vertical={false} />
          <XAxis dataKey="t" type="number" domain={["dataMin", "dataMax"]} tickFormatter={minLabel}
                 stroke="#6b7280" tickLine={false} axisLine={false} fontSize={11} />
          <YAxis reversed={reversed} domain={domain ?? ["auto", "auto"]} tickFormatter={fmt}
                 stroke="#6b7280" tickLine={false} axisLine={false} width={42} fontSize={11} />
          <Tooltip
            contentStyle={{ background: "#14181d", border: "1px solid #232a33", borderRadius: 10, fontSize: 12 }}
            labelFormatter={(t) => `${minLabel(Number(t))} min`}
            formatter={(v) => [`${fmt(Number(v))} ${unit}`, title]}
          />
          <Area type="monotone" dataKey={yKey} stroke={color} strokeWidth={2} fill={`url(#${gid})`}
                dot={false} activeDot={{ r: 4 }} connectNulls isAnimationActive={false} />
        </AreaChart>
      </ResponsiveContainer>
    </section>
  );
}
