import Header from "./components/Header.jsx";
import PatientCard from "./components/PatientCard.jsx";
import RiskPanel from "./components/RiskPanel.jsx";
import VitalsPanel from "./components/VitalsPanel.jsx";
import AgentStatusGrid from "./components/AgentStatusGrid.jsx";
import EventTimeline from "./components/EventTimeline.jsx";
import AlertPanel from "./components/AlertPanel.jsx";
import CameraPanel from "./components/CameraPanel.jsx";
import SensorHealthPanel from "./components/SensorHealthPanel.jsx";
import HistoricalCharts from "./components/HistoricalCharts.jsx";
import SimulationControls from "./components/SimulationControls.jsx";
import { useCareMeshSocket } from "./hooks/useCareMeshSocket.js";
import { api } from "./services/api.js";
import "./dashboard.css";

export default function App() {
  const { connected, state } = useCareMeshSocket();
  const visionAgent = state.agents.find((a) => a.agent_name === "vision_agent");

  return (
    <div className="cm-app">
      <Header connected={connected} monitoringStatus={state.patient?.monitoring_status} />

      <main className="cm-grid">
        <div className="cm-col cm-col--left">
          <PatientCard patient={state.patient} patientInteraction={state.patientInteraction} />
          <VitalsPanel vitals={state.vitals} />
          <CameraPanel visionAgent={visionAgent} />
          <SensorHealthPanel sensors={state.sensors} />
        </div>

        <div className="cm-col cm-col--center">
          <RiskPanel risk={state.risk} />
          <AgentStatusGrid agents={state.agents} />
          <HistoricalCharts history={state.history} />
        </div>

        <div className="cm-col cm-col--right">
          <AlertPanel alerts={state.alerts} />
          <EventTimeline events={state.events} />
        </div>
      </main>

      <SimulationControls api={api} />

      <footer className="cm-footer">
        CareMesh AI is a hackathon safety-monitoring prototype. It does not diagnose disease, provide
        medical treatment, or replace professional care or emergency services. All data shown is simulated
        unless real hardware is connected.
      </footer>
    </div>
  );
}
