const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    throw new Error(`Request failed: ${path} (${res.status})`);
  }
  return res.json();
}

export const api = {
  base: API_BASE,
  health: () => request("/api/health"),
  snapshot: () => request("/api/snapshot"),
  history: () => request("/api/history"),

  simulateNormal: () => request("/api/simulation/normal", { method: "POST" }),
  simulateFall: () => request("/api/simulation/fall", { method: "POST" }),
  simulateEmergency: (patientResponds) =>
    request("/api/simulation/emergency", {
      method: "POST",
      body: JSON.stringify({ patient_responds: patientResponds }),
    }),
  simulateAbnormalVitals: () => request("/api/simulation/abnormal-vitals", { method: "POST" }),
  simulateVoice: (phrase) =>
    request("/api/simulation/voice", { method: "POST", body: JSON.stringify({ phrase }) }),
  simulateSos: () => request("/api/simulation/sos", { method: "POST" }),
  simulateSensorFailure: (sensor) =>
    request("/api/simulation/sensor-failure", { method: "POST", body: JSON.stringify({ sensor }) }),
  recoverSensor: (sensor) =>
    request("/api/simulation/recover", { method: "POST", body: JSON.stringify({ sensor }) }),
};
