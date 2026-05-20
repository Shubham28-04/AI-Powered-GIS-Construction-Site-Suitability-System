export const storageKeys = {
  token: "geobuild_access_token",
  user: "geobuild_user",
};

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "/api/v1";

function getToken() {
  return localStorage.getItem(storageKeys.token) ?? "";
}

async function request(path, options = {}) {
  const headers = new Headers(options.headers ?? {});
  const body = options.body;
  const token = getToken();

  if (options.auth !== false && token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (body && !(body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });

  const isJson = response.headers.get("content-type")?.includes("application/json");
  const payload = isJson ? await response.json() : await response.text();
  if (!response.ok) {
    const message = typeof payload === "string" ? payload : payload.message || payload.detail || "Request failed.";
    throw new Error(message);
  }
  return payload;
}

export const api = {
  getConfig() {
    return request("/config", { auth: false });
  },
  signup(payload) {
    return request("/auth/signup", { method: "POST", body: JSON.stringify(payload), auth: false });
  },
  login(payload) {
    return request("/auth/login", { method: "POST", body: JSON.stringify(payload), auth: false });
  },
  forgotPassword(payload) {
    return request("/auth/forgot-password", { method: "POST", body: JSON.stringify(payload), auth: false });
  },
  resetPassword(payload) {
    return request("/auth/reset-password", { method: "POST", body: JSON.stringify(payload), auth: false });
  },
  getMe() {
    return request("/auth/me");
  },
  updateProfile(payload) {
    return request("/users/me", { method: "PUT", body: JSON.stringify(payload) });
  },
  getProjects(limit = 100, offset = 0) {
    return request(`/projects?limit=${limit}&offset=${offset}`);
  },
  createProject(payload) {
    return request("/projects", { method: "POST", body: JSON.stringify(payload) });
  },
  updateProject(projectId, payload) {
    return request(`/projects/${projectId}`, { method: "PUT", body: JSON.stringify(payload) });
  },
  getLocations(limit = 100, offset = 0, projectId) {
    const projectQuery = projectId ? `&project_id=${projectId}` : "";
    return request(`/locations?limit=${limit}&offset=${offset}${projectQuery}`);
  },
  saveLocation(payload) {
    return request("/locations", { method: "POST", body: JSON.stringify(payload) });
  },
  getLocationsGeoJson(limit = 500, projectId) {
    const projectQuery = projectId ? `&project_id=${projectId}` : "";
    return request(`/locations/geojson?limit=${limit}${projectQuery}`);
  },
  searchLocations(query, limit = 6, signal) {
    return request(`/locations/search?q=${encodeURIComponent(query)}&limit=${limit}`, { signal });
  },
  getLayers(projectId) {
    const projectQuery = projectId ? `?project_id=${projectId}` : "";
    return request(`/layers${projectQuery}`);
  },
  createLayer(payload) {
    return request("/layers", { method: "POST", body: JSON.stringify(payload) });
  },
  uploadLayer(formData) {
    return request("/layers/upload", { method: "POST", body: formData });
  },
  getGeofences(projectId) {
    const projectQuery = projectId ? `?project_id=${projectId}` : "";
    return request(`/layers/geofences${projectQuery}`);
  },
  createGeofence(payload) {
    return request("/layers/geofences", { method: "POST", body: JSON.stringify(payload) });
  },
  evaluateGeofences(payload) {
    return request("/layers/geofences/evaluate", { method: "POST", body: JSON.stringify(payload) });
  },
  getAnalyticsOverview() {
    return request("/analytics/overview");
  },
  polygonAnalysis(payload) {
    return request("/analytics/polygon-analysis", { method: "POST", body: JSON.stringify(payload) });
  },
  mapInsights(payload) {
    return request("/analytics/map-insights", { method: "POST", body: JSON.stringify(payload) });
  },
  getPredictions(limit = 20, offset = 0, projectId) {
    const projectQuery = projectId ? `&project_id=${projectId}` : "";
    return request(`/predictions?limit=${limit}&offset=${offset}${projectQuery}`);
  },
  createPrediction(formData) {
    return request("/predictions", { method: "POST", body: formData });
  },
  assistantChat(payload) {
    return request("/assistant/chat", { method: "POST", body: JSON.stringify(payload) });
  },
  getAdminOverview() {
    return request("/admin/overview");
  },
  getAdminUsers(limit = 100, offset = 0) {
    return request(`/admin/users?limit=${limit}&offset=${offset}`);
  },
  calculateDistance(payload) {
    return request("/gis/distance", { method: "POST", body: JSON.stringify(payload) });
  },
  buildRoute(payload) {
    return request("/gis/route", { method: "POST", body: JSON.stringify(payload) });
  },
};

export function buildWebSocketUrl(path = "/api/v1/live/ws") {
  const token = getToken();
  const protocol = window.location.protocol === "https:" ? "wss" : "ws";
  return `${protocol}://${window.location.host}${path}?token=${encodeURIComponent(token)}`;
}
