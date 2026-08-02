import { LineChart, Line, ResponsiveContainer, YAxis, Tooltip } from "recharts";

function toChartData(series) {
  return (series || []).map((p) => ({ t: p.t, v: typeof p.v === "number" ? p.v : null }));
}

function TrendMini({ title, series, color, unit, domain }) {
  const data = toChartData(series);
  const last = data.length ? data[data.length - 1].v : null;

  return (
    <div className="cm-trend">
      <div className="cm-trend__head">
        <span className="cm-trend__title">{title}</span>
        <span className="cm-trend__value" style={{ color }}>
          {last != null ? `${last}${unit}` : "—"}
        </span>
      </div>
      <ResponsiveContainer width="100%" height={64}>
        <LineChart data={data}>
          <YAxis hide domain={domain || ["auto", "auto"]} />
          <Tooltip
            contentStyle={{ background: "var(--surface-raised)", border: "1px solid var(--border)", borderRadius: 8, fontSize: 12 }}
            labelFormatter={() => ""}
            formatter={(value) => [`${value}${unit}`, title]}
          />
          <Line type="monotone" dataKey="v" stroke={color} strokeWidth={2} dot={false} isAnimationActive={false} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

export default function HistoricalCharts({ history }) {
  return (
    <section className="cm-card cm-history" aria-label="Historical trends">
      <div className="cm-card__eyebrow">Historical Trends</div>
      <div className="cm-history__grid">
        <TrendMini title="Heart Rate" series={history?.heart_rate} color="var(--critical)" unit=" bpm" />
        <TrendMini title="SpO₂" series={history?.spo2} color="var(--mesh)" unit="%" domain={[85, 100]} />
        <TrendMini title="Temperature" series={history?.temperature} color="var(--moderate)" unit="°C" />
        <TrendMini title="Risk Score" series={history?.risk_score} color="var(--high)" unit="" domain={[0, 100]} />
      </div>
    </section>
  );
}
