const LABELS = {
  vision_agent: "Vision",
  vitals_agent: "Vitals",
  voice_agent: "Voice",
  fusion_agent: "Fusion",
  risk_agent: "Risk",
  protocol_agent: "Protocol",
  patient_agent: "Patient",
  caregiver_agent: "Caregiver",
};

export default function AgentStatusGrid({ agents }) {
  return (
    <section className="cm-card" aria-label="Agent status">
      <div className="cm-card__eyebrow">Agent Mesh</div>
      <div className="cm-agent-grid">
        {(agents || []).map((agent) => (
          <div key={agent.agent_name} className={`cm-agent cm-agent--${agent.status.toLowerCase()}`}>
            <div className="cm-agent__top">
              <span className="cm-agent__dot" />
              <span className="cm-agent__name">{LABELS[agent.agent_name] || agent.agent_name}</span>
            </div>
            <div className="cm-agent__status">{agent.status}</div>
            <div className="cm-agent__summary" title={agent.summary}>{agent.summary}</div>
          </div>
        ))}
      </div>
    </section>
  );
}
