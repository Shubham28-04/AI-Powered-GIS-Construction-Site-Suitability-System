# API Summary

Base URL: `/api/v1`

## Auth

- `POST /auth/signup`
- `POST /auth/login`
- `POST /auth/forgot-password`
- `POST /auth/reset-password`
- `GET /auth/me`

## Users

- `PUT /users/me`

## Projects

- `GET /projects`
- `POST /projects`
- `GET /projects/{project_id}`
- `PUT /projects/{project_id}`

## Locations

- `GET /locations`
- `POST /locations`
- `GET /locations/geojson`
- `GET /locations/search`
- `GET /locations/{location_id}`

## GIS

- `POST /gis/distance`
- `POST /gis/route`

## Layers and geofences

- `GET /layers`
- `POST /layers`
- `POST /layers/upload`
- `GET /layers/geofences`
- `POST /layers/geofences`
- `POST /layers/geofences/evaluate`

## Analytics

- `GET /analytics/overview`
- `POST /analytics/polygon-analysis`
- `POST /analytics/map-insights`

## AI

- `GET /predictions`
- `POST /predictions`
- `POST /assistant/chat`

## Admin

- `GET /admin/overview`
- `GET /admin/users`

## Live

- `GET /live/status`
- `WS /live/ws?token=...`
