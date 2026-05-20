# Railway Deployment Guide

This guide deploys the current GeoBuild AI project as one Railway web service using the root `Dockerfile`.

## What gets deployed

- FastAPI backend
- built React frontend served by the backend
- current ML artifacts already stored in `ml_module/artifacts`

## Before you start

1. Push this project to GitHub.
2. Create a Railway account and log in.
3. Keep a strong production `SECRET_KEY` ready.

## Recommended production note

This project currently uses SQLite in local development. For a serious hosted deployment, use PostgreSQL instead of relying on an ephemeral filesystem.

If you only want a demo deployment first, the app can still run as a single Railway service.

## Step 1. Open Railway

1. Go to Railway.
2. Click `New Project`.
3. Choose `Deploy from GitHub repo`.
4. Select this repository.

## Step 2. Confirm Docker deployment

Railway should detect the root `Dockerfile`.

If Railway does not use it automatically:

1. Open the service.
2. Go to `Variables`.
3. Add:

```text
RAILWAY_DOCKERFILE_PATH=Dockerfile
```

## Step 3. Add environment variables

Open the service `Variables` tab and add at least these:

```text
APP_ENV=production
SECRET_KEY=replace-with-a-long-random-secret
ACCESS_TOKEN_EXPIRE_MINUTES=720
PASSWORD_RESET_EXPIRE_MINUTES=30
REQUEST_LIMIT_PER_MINUTE=120
DEFAULT_LATITUDE=20.5937
DEFAULT_LONGITUDE=78.9629
DEFAULT_ZOOM=4.8
GEOCODER_USER_AGENT=geobuild-ai-platform/3.0
GEOCODER_TIMEOUT_SECONDS=8.0
MAPBOX_ACCESS_TOKEN=
ENABLE_DEV_RESET_TOKENS=false
SEED_ADMIN_EMAIL=admin@geobuild.ai
SEED_ADMIN_PASSWORD=change-this-password
ALLOWED_ORIGINS=https://your-railway-domain.up.railway.app
FRONTEND_DEV_ORIGIN=https://your-railway-domain.up.railway.app
```

## Step 4. Deploy the service

1. After adding variables, click `Deploy`.
2. Wait for the build and deployment logs to finish.
3. Open the generated Railway domain.

The app should serve:

- frontend at `/`
- backend API under `/api/v1`
- docs at `/docs`

## Step 5. Test the deployment

After the first successful deployment:

1. Open the Railway public URL.
2. Check the login page.
3. Sign in with the seed admin account.
4. Open the dashboard.
5. Run one site analysis.
6. Open Field Tools and Map Review.
7. Open `/docs` and confirm the FastAPI docs load.

## Step 6. Optional PostgreSQL upgrade

For better hosted persistence:

1. In Railway, click `New` inside the same project.
2. Add a `PostgreSQL` database.
3. Migrate the backend from SQLite to PostgreSQL before relying on production data.

The current codebase does not yet switch automatically from SQLite to PostgreSQL, so this step is a recommended next production improvement, not an automatic one.

## Step 7. Redeploy when you push updates

If GitHub autodeploy is enabled, Railway will rebuild after new pushes.

If not:

1. Open the service.
2. Go to `Deployments`.
3. Trigger a redeploy manually.

## Troubleshooting

### Build succeeds but app does not open

- confirm Railway assigned a public domain
- confirm the service is listening on Railway's `PORT`
- confirm deployment logs show `uvicorn` started successfully

### Frontend opens but API calls fail

- check `ALLOWED_ORIGINS`
- confirm the backend is serving `/api/v1/config`
- review browser network errors in the deployed app

### Login fails immediately

- confirm `SEED_ADMIN_EMAIL` and `SEED_ADMIN_PASSWORD`
- check whether the database was reset between deploys

### Password reset token appears in production

- set `ENABLE_DEV_RESET_TOKENS=false`

## Minimal Railway demo setup summary

If you want the fastest possible first deployment:

1. Deploy the GitHub repo.
2. Use the root `Dockerfile`.
3. Add `APP_ENV`, `SECRET_KEY`, `ALLOWED_ORIGINS`, `FRONTEND_DEV_ORIGIN`, `SEED_ADMIN_EMAIL`, and `SEED_ADMIN_PASSWORD`.
4. Deploy.
5. Open the Railway URL and test login, dashboard, and analysis.
