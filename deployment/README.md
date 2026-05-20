# Deployment Guide

## Free-tier target split

- Frontend:
  - Vercel or Netlify
- Backend:
  - Render, Railway, or Fly.io
- Database:
  - Neon PostgreSQL or Supabase PostgreSQL

## Recommended production shape

1. Build the React frontend.
2. Deploy the FastAPI backend as the main API service.
3. Point the frontend `VITE_API_BASE_URL` at the deployed backend URL.
4. Store `SECRET_KEY`, `ALLOWED_ORIGINS`, and `MAPBOX_ACCESS_TOKEN` in platform environment variables.
5. Replace local SQLite with managed PostgreSQL for shared production data.

## Docker

- `deployment/Dockerfile.app` builds the frontend and serves the platform through FastAPI.
- `deployment/docker-compose.yml` provides a simple local container workflow.
