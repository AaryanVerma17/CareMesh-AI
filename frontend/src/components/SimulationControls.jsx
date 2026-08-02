import { useState } from "react";

const BUTTONS = [
  { key: "normal", label: "Normal Activity", tone: "safe" },
  { key: "fall", label: "Simulate Fall", tone: "high" },
  { key: "fall_response", label: "Fall + Response", tone: "moderate" },
  { key: "fall_no_response", label: "Fall + No Response", tone: "critical", featured: true },
  { key: "abnormal_vitals", label: "Abnormal Vitals", tone: "moderate" },
  { key: "voice", label: "Voice Distress", tone: "high" },
  { key: "sos", label: "Trigger SOS", tone: "critical" },
  { key: "sensor_failure", label: "Sensor Failure", tone: "moderate" },
  { key: "recover", label: "Recover Sensor", tone: "safe" },
];

export default function SimulationControls({ api }) {
  const [busy, setBusy] = useState(null);

  const run = async (key) => {
    setBusy(key);
    try {
      switch (key) {
        case "normal":
          await api.simulateNormal();
          break;
        case "fall":
          await api.simulateFall();
          break;
        case "fall_response":
          await api.simulateEmergency(true);
          break;
        case "fall_no_response":
          await api.simulateEmergency(false);
          break;
        case "abnormal_vitals":
          await api.simulateAbnormalVitals();
          break;
        case "voice":
          await api.simulateVoice("I need help");
          break;
        case "sos":
          await api.simulateSos();
          break;
        case "sensor_failure":
          await api.simulateSensorFailure("MAX30102");
          break;
        case "recover":
          await api.recoverSensor("MAX30102");
          break;
        default:
          break;
      }
    } catch (err) {
      console.error(err);
    } finally {
      setBusy(null);
    }
  };

  return (
    <section className="cm-controls" aria-label="Simulation controls">
      <div className="cm-controls__title">Demo Controls</div>
      <div className="cm-controls__row">
        {BUTTONS.map((b) => (
          <button
            key={b.key}
            className={`cm-btn cm-btn--${b.tone} ${b.featured ? "cm-btn--featured" : ""}`}
            onClick={() => run(b.key)}
            disabled={busy === b.key}
          >
            {busy === b.key ? "Running…" : b.label}
          </button>
        ))}
      </div>
    </section>
  );
}
