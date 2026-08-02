const SEVERITY_DOT = {
  LOW: "var(--safe)",
  MODERATE: "var(--moderate)",
  HIGH: "var(--high)",
  CRITICAL: "var(--critical)",
};

function fmtTime(ts) {
  try {
    return new Date(ts).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
  } catch {
    return ts;
  }
}

export default function EventTimeline({ events }) {
  return (
    <section className="cm-card cm-timeline" aria-label="Event timeline">
      <div className="cm-card__eyebrow">Event Timeline</div>
      <div className="cm-timeline__list">
        {(!events || events.length === 0) && (
          <div className="cm-empty">No events yet. Trigger a simulation to see the pipeline in action.</div>
        )}
        {events?.map((e) => (
          <div key={e.event_id} className="cm-timeline__row">
            <span className="cm-timeline__dot" style={{ background: SEVERITY_DOT[e.severity] || "var(--mesh)" }} />
            <span className="cm-timeline__time">{fmtTime(e.timestamp)}</span>
            <span className="cm-timeline__source">{e.source.replace("_agent", "")}</span>
            <span className="cm-timeline__type">{e.event_type.replaceAll("_", " ")}</span>
            <span className="cm-timeline__confidence">{Math.round((e.confidence || 0) * 100)}%</span>
          </div>
        ))}
      </div>
    </section>
  );
}
