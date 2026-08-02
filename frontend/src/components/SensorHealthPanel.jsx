const LABELS = {
  MAX30102: "MAX30102 (HR/SpO₂)",
  MPU6050: "MPU6050 (Motion)",
  MLX90614: "MLX90614 (Temp)",
  SOS_BUTTON: "SOS Button",
  CAMERA: "Camera",
  MICROPHONE: "Microphone",
  NETWORK: "Network",
};

export default function SensorHealthPanel({ sensors }) {
  const entries = Object.entries(sensors || {});
  return (
    <section className="cm-card" aria-label="Sensor health">
      <div className="cm-card__eyebrow">Sensor Health</div>
      <div className="cm-sensor-list">
        {entries.map(([key, status]) => (
          <div key={key} className="cm-sensor-row">
            <span className={`cm-sensor-dot cm-sensor-dot--${status.toLowerCase()}`} />
            <span className="cm-sensor-name">{LABELS[key] || key}</span>
            <span className={`cm-sensor-status cm-sensor-status--${status.toLowerCase()}`}>{status}</span>
          </div>
        ))}
      </div>
    </section>
  );
}
