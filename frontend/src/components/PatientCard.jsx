export default function PatientCard({ patient, patientInteraction }) {
  return (
    <section className="cm-card cm-patient" aria-label="Patient overview">
      <div className="cm-card__eyebrow">Patient</div>
      <div className="cm-patient__name">{patient?.name || "Demo Patient"}</div>
      <div className="cm-patient__meta">
        Age {patient?.age ?? "—"} · Monitoring status{" "}
        <strong className={`cm-status-word cm-status-word--${(patient?.monitoring_status || "SAFE").toLowerCase()}`}>
          {patient?.monitoring_status || "SAFE"}
        </strong>
      </div>

      {patientInteraction && patientInteraction.status !== "idle" && (
        <div className={`cm-checkin cm-checkin--${patientInteraction.status}`}>
          <div className="cm-checkin__label">Check-in</div>
          {patientInteraction.prompt && <div className="cm-checkin__prompt">“{patientInteraction.prompt}”</div>}
          {patientInteraction.status === "awaiting_response" && (
            <div className="cm-checkin__waiting">Awaiting patient response…</div>
          )}
          {patientInteraction.status === "responded_ok" && (
            <div className="cm-checkin__response">Response: “{patientInteraction.response}”</div>
          )}
          {patientInteraction.status === "no_response" && (
            <div className="cm-checkin__response cm-checkin__response--none">No response received</div>
          )}
        </div>
      )}
    </section>
  );
}
