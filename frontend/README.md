# CareMesh AI — Dashboard

React (Vite) real-time healthcare safety monitoring dashboard. See the
project root [README.md](../README.md) for full setup instructions.

```bash
npm install
cp .env.example .env.local
npm run dev
```

Connects to the backend via REST (`VITE_API_BASE_URL`) and WebSocket
(`VITE_WS_URL`), both defaulting to `localhost:8000`.
