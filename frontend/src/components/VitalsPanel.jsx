const METRICS = [
  { key: "heart_rate", label: "Heart Rate", unit: "bpm", normal: [60, 100] },
  { key: "spo2", label: "SpO₂", unit: "%", normal: [95, 100] },
  { key: "temperature", label: "Temperature", unit: "°C", normal: [36.1, 37.5] },
];

function metricState(value, [lo, hi]) {
  if (value == null) return "unknown";
  if (value < lo || value > hi) return "flag";
  return "ok";
}

export default function VitalsPanel({ vitals }) {
  return (
    <section className="cm-card" aria-label="Live vitals">
      <div className="cm-card__eyebrow">Live Vitals</div>
      <div className="cm-vitals-grid">
        {METRICS.map(({ key, label, unit, normal }) => {
          const value = vitals?.[key];
          const state = metricState(value, normal);
          return (
            <div key={key} className={`cm-vital cm-vital--${state}`}>
              <div className="cm-vital__label">{label}</div>
              <div className="cm-vital__value">
                {value != null ? value : "—"}
                <span className="cm-vital__unit">{unit}</span>
              </div>
            </div>
          );
        })}
        <div className="cm-vital">
          <div className="cm-vital__label">Activity</div>
          <div className="cm-vital__value cm-vital__value--text">
            {(vitals?.activity_level || "unknown").replaceAll("_", " ")}
          </div>
        </div>
      </div>
    </section>
  );
}
