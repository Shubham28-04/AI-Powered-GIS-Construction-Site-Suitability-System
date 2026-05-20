# GeoBuild AI Platform

GeoBuild AI is now a production-style GIS + AI platform instead of a prototype dashboard. The project combines:

- a secure React + Vite frontend with authentication, protected routes, dark/light theme, dashboards, and map-first workflows
- a modular FastAPI backend with JWT auth, role-based access, projects, locations, layers, geofences, analytics, AI assistant, and WebSocket support
- the original lightweight ML pipeline for soil classification, GIS feature fusion, AGIRE suitability scoring, risk prediction, candidate ranking, and uncertainty-aware recommendations

## Updated project structure

```text
gis-ai-project/
  backend/
    .env.example
    README.md
    requirements.txt
    app/
      api/
      core/
      db/
      repositories/
      schemas/
      services/
      main.py
  frontend/
    .env.example
    package.json
    vite.config.js
    src/
      components/
      contexts/
      hooks/
      lib/
      pages/
      App.jsx
      main.jsx
      styles.css
  ml_module/
    optimize.py
    pipeline.py
    placement.py
    artifacts/
  database/
    README.md
    postgis_extensions.sql
  deployment/
    Dockerfile.app
    docker-compose.yml
    render.yaml
    vercel.json
    README.md
  scripts/
    setup.ps1
    run_backend.ps1
    run_frontend.ps1
    run_fullstack.ps1
    optimize_ml.ps1
  docs/
    api.md
    cleanup-report.md
    system_architecture.png
```

## Major features

### Product platform

- login, signup, forgot password, JWT session, protected routes
- user profile and admin-only views
- project portfolio management
- polished dashboard layout with sidebar, topbar, responsive panels, and toasts
- dark/light theme and motion-driven transitions

### GIS

- interactive map workspace
- street, terrain, and satellite basemap switching
- marker clustering and heatmap visualization
- GeoJSON upload and overlay support
- route and distance calculation
- polygon drawing and polygon analysis
- geofencing and point-in-zone evaluation
- live location tracking and WebSocket event feed

### AI

- CNN soil classification
- multi-resolution data fusion
- AGIRE suitability scoring
- AI-based building placement ranking
- uncertainty-aware confidence scoring
- AI assistant for workspace summaries
- stored prediction history for project insights

## Backend APIs

See [docs/api.md](/C:/Users/HP/OneDrive/Desktop/gis-ai-project/docs/api.md) for the full endpoint summary.

## Setup

### 1. Environment

```powershell
cd C:\Users\HP\OneDrive\Desktop\gis-ai-project
Copy-Item backend\.env.example backend\.env -ErrorAction SilentlyContinue
Copy-Item frontend\.env.example frontend\.env -ErrorAction SilentlyContinue
```

### 2. Install backend dependencies

```powershell
cd C:\Users\HP\OneDrive\Desktop\gis-ai-project
ml_module\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

### 3. Install frontend dependencies

```powershell
cd C:\Users\HP\OneDrive\Desktop\gis-ai-project\frontend
npm.cmd install
```

## Run locally

### Backend

```powershell
cd C:\Users\HP\OneDrive\Desktop\gis-ai-project
ml_module\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

### Frontend

```powershell
cd C:\Users\HP\OneDrive\Desktop\gis-ai-project\frontend
npm.cmd run dev
```

### URLs

- frontend: `http://127.0.0.1:5173`
- backend docs: `http://127.0.0.1:8000/docs`

## Production-style local run

```powershell
cd C:\Users\HP\OneDrive\Desktop\gis-ai-project\frontend
npm.cmd run build
cd ..
ml_module\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Open:

- `http://127.0.0.1:8000`

## PowerShell helper scripts

- [scripts/setup.ps1](/C:/Users/HP/OneDrive/Desktop/gis-ai-project/scripts/setup.ps1)
- [scripts/run_backend.ps1](/C:/Users/HP/OneDrive/Desktop/gis-ai-project/scripts/run_backend.ps1)
- [scripts/run_frontend.ps1](/C:/Users/HP/OneDrive/Desktop/gis-ai-project/scripts/run_frontend.ps1)
- [scripts/run_fullstack.ps1](/C:/Users/HP/OneDrive/Desktop/gis-ai-project/scripts/run_fullstack.ps1)
- [scripts/optimize_ml.ps1](/C:/Users/HP/OneDrive/Desktop/gis-ai-project/scripts/optimize_ml.ps1)

## Low-resource ML optimization

### Use the existing artifacts

```powershell
ml_module\.venv\Scripts\python.exe -m ml_module.predict --model-dir ml_module/artifacts --soil-image ml_module/real_dataset/Orignal-Dataset/Black_Soil/1.jpg --slope 7 --elevation 150 --rainfall 120
```

### Train a smaller run

```powershell
ml_module\.venv\Scripts\python.exe -m ml_module.train --dataset-root ml_module/real_dataset --metadata ml_module/real_dataset/metadata.csv --output-dir ml_module/artifacts_low_resource --epochs 4 --batch-size 8 --image-size 48 --cpu
```

### Prune the CNN

```powershell
ml_module\.venv\Scripts\python.exe -m ml_module.optimize --model-dir ml_module/artifacts --output-dir ml_module/artifacts_optimized --prune-amount 0.20
```

## Database note

- Local development uses SQLite.
- The default runtime database path is outside the OneDrive project tree to avoid file-lock and disk I/O problems:
  - `%LOCALAPPDATA%\GeoBuildAI\geobuild_ai.db`
- For production, move to PostgreSQL + PostGIS using the notes in [database/README.md](/C:/Users/HP/OneDrive/Desktop/gis-ai-project/database/README.md).

## Deployment

- deployment assets live under [deployment/README.md](/C:/Users/HP/OneDrive/Desktop/gis-ai-project/deployment/README.md)
- Docker entrypoint: [deployment/Dockerfile.app](/C:/Users/HP/OneDrive/Desktop/gis-ai-project/deployment/Dockerfile.app)
- Render blueprint: [deployment/render.yaml](/C:/Users/HP/OneDrive/Desktop/gis-ai-project/deployment/render.yaml)
- Vercel rewrite config: [deployment/vercel.json](/C:/Users/HP/OneDrive/Desktop/gis-ai-project/deployment/vercel.json)

## Cleanup report

See [docs/cleanup-report.md](/C:/Users/HP/OneDrive/Desktop/gis-ai-project/docs/cleanup-report.md).

## Verification completed

- backend import passed
- frontend production build passed
- secure auth flow passed in backend smoke tests
- project, location, layer, geofence, analytics, assistant, GIS route/distance, and AI prediction endpoints passed in smoke tests

## Future improvements

- swap local SQLite for PostgreSQL + PostGIS in production
- add email delivery for forgot-password instead of development reset tokens
- move large public tile and geocoding traffic behind provider-specific quotas and caching
- add background jobs for heavier analytics and batched prediction pipelines
- add team invitations and shared project collaboration
