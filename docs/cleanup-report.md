# Cleanup Report

## Removed stale or duplicate project files

- `backend/app/static/`
  - old duplicate static frontend that no longer matches the React app
- `frontend/assets/`
  - replaced by the new React + Vite frontend source tree
- `ml_module/test_dataset/`
  - synthetic test training data not needed for runtime or portfolio deployment

## Removed runtime junk and caches

- `backend/data/locations.json`
- `backend/data/locations.sqlite3`
- `backend/data/locations.sqlite3-journal`
- `backend/data/geobuild_ai.db`
- `backend/data/geobuild_ai.db-journal`
- all discovered `__pycache__/` directories under the project

## Why this cleanup matters

- reduces confusion between old and active frontend code
- removes dead local database artifacts
- shrinks the repo by dropping synthetic test data
- makes the runtime architecture clearer for deployment and maintenance
