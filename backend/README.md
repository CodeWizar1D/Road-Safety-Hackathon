# FastAPI backend

The local FastAPI service and threaded processing pipeline live in `src/safephase/api/`. Run from the repository root after `python -m pip install -e .` with:

```powershell
uvicorn safephase.api.main:app --app-dir src --host 127.0.0.1 --port 8000 --reload --env-file .env
```

Interactive API docs are served at `/docs`. Local video paths and webcam indexes can be started through the processing API. SQLite event/status data is stored at the configured `DATABASE_URL`. Hardware output is disabled by default.
