function fmtTime(ts) {
  try {
    return new Date(ts).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
  } catch {
    return ts;
  }
}

export default function AlertPanel({ alerts }) {
  const active = alerts || [];

  return (
    <section className="cm-card cm-alerts" aria-label="Active alerts">
      <div className="cm-card__eyebrow">Alerts</div>
      {active.length === 0 ? (
        <div className="cm-empty">No active alerts. All monitored signals within expected range.</div>
      ) : (
        <div className="cm-alerts__list">
          {active.map((a) => (
            <div key={a.id} className={`cm-alert cm-alert--${a.severity.toLowerCase()}`}>
              <div className="cm-alert__head">
                <span className="cm-alert__severity">{a.severity}</span>
                <span className="cm-alert__time">{fmtTime(a.timestamp)}</span>
              </div>
              <div className="cm-alert__title">{a.title}</div>
              <div className="cm-alert__message">{a.message}</div>
              {a.evidence && (
                <ul className="cm-alert__evidence">
                  {a.evidence.slice(0, 3).map((ev, i) => (
                    <li key={i}>{ev}</li>
                  ))}
                </ul>
              )}
              {a.protocol && (
                <div className="cm-alert__protocol">
                  <div className="cm-alert__protocol-title">Protocol: {a.protocol.title}</div>
                  <ol>
                    {a.protocol.steps.slice(0, 3).map((s, i) => (
                      <li key={i}>{s}</li>
                    ))}
                  </ol>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
