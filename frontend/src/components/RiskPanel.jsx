const SEVERITY_COLOR = {
  LOW: "var(--safe)",
  MODERATE: "var(--moderate)",
  HIGH: "var(--high)",
  CRITICAL: "var(--critical)",
};

function RiskGauge({ score = 0, severity = "LOW" }) {
  const radius = 66;
  const circumference = 2 * Math.PI * radius;
  const pct = Math.max(0, Math.min(100, score)) / 100;
  const offset = circumference * (1 - pct);
  const color = SEVERITY_COLOR[severity] || "var(--safe)";

  return (
    <div className="cm-gauge">
      <svg width="160" height="160" viewBox="0 0 160 160">
        <circle cx="80" cy="80" r={radius} stroke="var(--border-soft)" strokeWidth="12" fill="none" />
        <circle
          cx="80"
          cy="80"
          r={radius}
          stroke={color}
          strokeWidth="12"
          fill="none"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          transform="rotate(-90 80 80)"
          style={{ transition: "stroke-dashoffset 0.6s ease, stroke 0.4s ease" }}
        />
      </svg>
      <div className="cm-gauge__center">
        <div className="cm-gauge__score" style={{ color }}>{score}</div>
        <div className="cm-gauge__scale">/ 100</div>
      </div>
    </div>
  );
}

export default function RiskPanel({ risk }) {
  const severity = risk?.severity || "LOW";
  const color = SEVERITY_COLOR[severity];

  return (
    <section className="cm-card cm-risk" aria-label="Risk assessment">
      <div className="cm-card__eyebrow">Risk Assessment</div>

      <div className="cm-risk__top">
        <RiskGauge score={risk?.risk_score ?? 0} severity={severity} />
        <div className="cm-risk__meta">
          <div className="cm-risk__severity" style={{ color }}>{severity}</div>
          <div className="cm-risk__confidence">Confidence: {risk?.confidence ?? "—"}%</div>
          <div className="cm-risk__event">Event: {(risk?.event || "monitoring_update").replaceAll("_", " ")}</div>
        </div>
      </div>

      <div className="cm-risk__evidence">
        <div className="cm-risk__evidence-title">Why this score</div>
        <ul>
          {(risk?.evidence || ["No significant deviations detected."]).map((e, i) => (
            <li key={i}>{e}</li>
          ))}
        </ul>
      </div>

      <div className="cm-risk__action">
        <span className="cm-risk__action-label">Recommended action</span>
        <span>{risk?.recommended_action || "Continue routine monitoring."}</span>
      </div>

      <div className="cm-risk__disclaimer">
        {risk?.disclaimer || "Prototype safety score. Not clinically validated. Not a diagnosis."}
      </div>
    </section>
  );
}
