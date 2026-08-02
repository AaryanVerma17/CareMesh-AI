function MeshMark() {
  return (
    <svg width="30" height="30" viewBox="0 0 32 32" aria-hidden="true">
      <circle cx="8" cy="10" r="2.4" fill="var(--mesh)" />
      <circle cx="24" cy="10" r="2.4" fill="var(--mesh)" />
      <circle cx="16" cy="23" r="2.8" fill="var(--safe)" />
      <path d="M8 10L16 23L24 10" stroke="var(--border)" strokeWidth="1.4" fill="none" />
      <path d="M8 10L24 10" stroke="var(--border)" strokeWidth="1.4" fill="none" />
    </svg>
  );
}

export default function Header({ connected, monitoringStatus }) {
  return (
    <header className="cm-header">
      <div className="cm-header__brand">
        <MeshMark />
        <div>
          <div className="cm-header__title">CareMesh AI</div>
          <div className="cm-header__subtitle">Agentic Safety &amp; Remote Monitoring — Prototype</div>
        </div>
      </div>

      <div className="cm-header__status">
        <span className={`cm-pill cm-pill--${(monitoringStatus || "SAFE").toLowerCase()}`}>
          <span className="cm-pill__dot" />
          {monitoringStatus || "SAFE"}
        </span>
        <span className={`cm-conn ${connected ? "is-live" : "is-down"}`}>
          <span className="cm-conn__dot" />
          {connected ? "Live" : "Reconnecting…"}
        </span>
      </div>
    </header>
  );
}
