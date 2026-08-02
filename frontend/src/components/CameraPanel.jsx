export default function CameraPanel({ visionAgent }) {
  const summary = visionAgent?.summary || "Analyzing camera feed…";
  const status = visionAgent?.status || "ACTIVE";

  return (
    <section className="cm-card cm-camera" aria-label="Camera / vision status">
      <div className="cm-card__eyebrow">Camera Feed (Simulated)</div>
      <div className="cm-camera__frame">
        <div className="cm-camera__scan" />
        <div className="cm-camera__grid" />
        <div className="cm-camera__badge">
          <span className={`cm-agent__dot cm-agent__dot--inline cm-agent--${status.toLowerCase()}`} />
          SIM CAM 01
        </div>
        <div className="cm-camera__caption">{summary}</div>
      </div>
    </section>
  );
}
