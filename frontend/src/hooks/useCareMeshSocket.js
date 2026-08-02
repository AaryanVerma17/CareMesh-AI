import { useEffect, useRef, useState, useCallback } from "react";

const WS_URL = import.meta.env.VITE_WS_URL || "ws://localhost:8000/ws";

/**
 * Connects to the CareMesh AI /ws endpoint and folds incoming messages into
 * a single live-state object the dashboard renders from. Reconnects
 * automatically with backoff if the connection drops.
 */
export function useCareMeshSocket() {
  const [connected, setConnected] = useState(false);
  const [state, setState] = useState({
    patient: null,
    vitals: null,
    risk: null,
    agents: [],
    sensors: {},
    events: [],
    alerts: [],
    history: {},
    patientInteraction: null,
    emergencyTimeline: null,
  });
  const wsRef = useRef(null);
  const retryRef = useRef(0);

  const connect = useCallback(() => {
    const ws = new WebSocket(WS_URL);
    wsRef.current = ws;

    ws.onopen = () => {
      setConnected(true);
      retryRef.current = 0;
    };

    ws.onclose = () => {
      setConnected(false);
      const delay = Math.min(1000 * 2 ** retryRef.current, 10000);
      retryRef.current += 1;
      setTimeout(connect, delay);
    };

    ws.onerror = () => {
      ws.close();
    };

    ws.onmessage = (event) => {
      let message;
      try {
        message = JSON.parse(event.data);
      } catch {
        return;
      }
      applyMessage(message);
    };
  }, []);

  const applyMessage = (message) => {
    const { type, data } = message;
    setState((prev) => {
      switch (type) {
        case "snapshot":
          return {
            ...prev,
            patient: data.patient,
            vitals: data.vitals,
            risk: data.risk,
            agents: data.agents,
            sensors: data.sensors,
            events: data.recent_events || [],
            alerts: data.active_alerts || [],
            history: data.history || {},
          };
        case "vitals_update":
          return { ...prev, vitals: data };
        case "risk_update":
          return { ...prev, risk: data };
        case "agent_status":
          return { ...prev, agents: data.agents };
        case "sensor_health":
          return { ...prev, sensors: data };
        case "event":
          return { ...prev, events: [data, ...prev.events].slice(0, 60) };
        case "alert":
          return { ...prev, alerts: [data, ...prev.alerts].slice(0, 30) };
        case "patient_interaction":
          return { ...prev, patientInteraction: data };
        case "emergency_timeline":
          return { ...prev, emergencyTimeline: data };
        default:
          return prev;
      }
    });
  };

  useEffect(() => {
    connect();
    return () => wsRef.current?.close();
  }, [connect]);

  return { connected, state };
}
