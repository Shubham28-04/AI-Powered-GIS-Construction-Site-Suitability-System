# GeoBuild AI Backend

The backend is now a modular FastAPI service for the full GeoBuild AI platform.

## Main capabilities

- JWT authentication and role-based access
- project, location, layer, and geofence storage
- GIS distance, route, polygon, and map insight APIs
- AI prediction persistence and assistant workflows
- WebSocket live update channel

## Local run

```powershell
cd C:\Users\HP\OneDrive\Desktop\gis-ai-project
Copy-Item backend\.env.example backend\.env -ErrorAction SilentlyContinue
ml_module\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
ml_module\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

## Runtime note

- local SQLite defaults to `%LOCALAPPDATA%\GeoBuildAI\geobuild_ai.db`
- this avoids OneDrive locking problems inside the project directory

See the root [README.md](/C:/Users/HP/OneDrive/Desktop/gis-ai-project/README.md) for the full platform guide.
