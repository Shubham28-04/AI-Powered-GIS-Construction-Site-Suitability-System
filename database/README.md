# Database Notes

## Local runtime

- The backend uses SQLite by default for local development.
- To avoid OneDrive file locking issues, the runtime database defaults to:
  - `%LOCALAPPDATA%\GeoBuildAI\geobuild_ai.db`
- You can override it with `DATABASE_PATH` in `backend/.env`.

## Production target

- Recommended production stack:
  - PostgreSQL + PostGIS
  - managed by Neon or Supabase
- Store users, projects, saved locations, uploaded layers, geofences, and prediction history in Postgres.
- Keep heavyweight ML training datasets outside the deployed database and runtime image.
