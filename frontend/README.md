# React dashboard

The integrated React/Vite dashboard remains at the repository root so the existing Vite and Pages workflow can build it. It polls the local FastAPI API and renders backend status, detections, events and device state. If the API is unavailable it shows a clear unavailable state; it does not fall back to synthetic detections or risk events.

Run `npm ci` and `npm run dev` from the repository root. The API base defaults to `http://127.0.0.1:8000` and can be set with `VITE_API_BASE_URL`.
