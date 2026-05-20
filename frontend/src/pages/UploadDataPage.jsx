import { lazy, Suspense, useEffect, useMemo, useState } from "react";
import { Activity, Compass, FolderSearch, MapPinned, Route, Sparkles } from "lucide-react";

import { Button, EmptyState, Input, MetricCard, PageShell, Panel, Select, Tag } from "../components/ui";
import { useToast } from "../contexts/ToastContext";
import { useGeolocation } from "../hooks/useGeolocation";
import { api } from "../lib/api";
import { buildFeatureCollection } from "../lib/geojson";

const MapView = lazy(() => import("../components/MapView"));

function parseCoordinatePair(rawLatitude, rawLongitude) {
  const latitude = Number(rawLatitude);
  const longitude = Number(rawLongitude);
  if (!Number.isFinite(latitude) || !Number.isFinite(longitude)) {
    return null;
  }
  if (latitude < -90 || latitude > 90 || longitude < -180 || longitude > 180) {
    return null;
  }
  return {
    latitude: Number(latitude.toFixed(6)),
    longitude: Number(longitude.toFixed(6)),
  };
}

function haversineKm(latitudeA, longitudeA, latitudeB, longitudeB) {
  const radiusKm = 6371.0088;
  const toRadians = (value) => (value * Math.PI) / 180;
  const deltaLatitude = toRadians(latitudeB - latitudeA);
  const deltaLongitude = toRadians(longitudeB - longitudeA);
  const left = toRadians(latitudeA);
  const right = toRadians(latitudeB);
  const a =
    Math.sin(deltaLatitude / 2) ** 2 +
    Math.cos(left) * Math.cos(right) * Math.sin(deltaLongitude / 2) ** 2;
  return 2 * radiusKm * Math.asin(Math.sqrt(a));
}

function buildSelectedLocation(location) {
  return {
    ...location,
    latitude: Number(Number(location.latitude).toFixed(6)),
    longitude: Number(Number(location.longitude).toFixed(6)),
    name: location.name || location.label || "Selected point",
    source: location.source || "map",
  };
}

const featureCards = [
  {
    title: "Quick Coordinate Save",
    description: "Save a site point directly from typed coordinates or a clicked map point.",
    icon: MapPinned,
  },
  {
    title: "Live Route Planner",
    description: "Plan distance, direction, and route time between live or saved site points.",
    icon: Route,
  },
  {
    title: "Nearest Site Finder",
    description: "See which saved point is closest to your current location.",
    icon: Compass,
  },
  {
    title: "Workspace Radar",
    description: "Track project health, recent AI runs, and risk activity in one place.",
    icon: Activity,
  },
];

export function UploadDataPage() {
  const { pushToast } = useToast();
  const [config, setConfig] = useState(null);
  const [overview, setOverview] = useState(null);
  const [projects, setProjects] = useState([]);
  const [locations, setLocations] = useState([]);
  const [locationsGeoJson, setLocationsGeoJson] = useState(buildFeatureCollection());
  const [predictions, setPredictions] = useState([]);
  const [selectedLocation, setSelectedLocation] = useState(null);
  const [basemapKey, setBasemapKey] = useState("street");
  const [bookmarkForm, setBookmarkForm] = useState({
    name: "",
    latitude: "",
    longitude: "",
  });
  const [routeForm, setRouteForm] = useState({
    originMode: "current",
    originLocationId: "",
    originLatitude: "",
    originLongitude: "",
    destinationLocationId: "",
  });
  const [routeSummary, setRouteSummary] = useState(null);
  const [distanceSummary, setDistanceSummary] = useState(null);
  const { position, locateOnce } = useGeolocation();

  const emptyGeoJson = useMemo(() => buildFeatureCollection(), []);

  useEffect(() => {
    locateOnce();
  }, []);

  useEffect(() => {
    refresh();
  }, []);

  async function refresh() {
    try {
      const [configResponse, overviewResponse, projectResponse, locationResponse, geoJsonResponse, predictionResponse] = await Promise.all([
        api.getConfig(),
        api.getAnalyticsOverview(),
        api.getProjects(100, 0),
        api.getLocations(100, 0),
        api.getLocationsGeoJson(500),
        api.getPredictions(10, 0),
      ]);
      setConfig(configResponse);
      setOverview(overviewResponse);
      setProjects(projectResponse.items);
      setLocations(locationResponse.items);
      setLocationsGeoJson(geoJsonResponse);
      setPredictions(predictionResponse.items);
      setBasemapKey(Object.keys(configResponse.map_styles ?? {})[0] ?? "street");
    } catch (error) {
      pushToast({ title: "Field tools unavailable", message: error.message, tone: "warning" });
    }
  }

  const nearestLocation = useMemo(() => {
    if (!position || !locations.length) {
      return null;
    }

    let bestLocation = null;
    let bestDistance = Number.POSITIVE_INFINITY;
    for (const location of locations) {
      const distanceKm = haversineKm(position.latitude, position.longitude, location.latitude, location.longitude);
      if (distanceKm < bestDistance) {
        bestDistance = distanceKm;
        bestLocation = {
          ...location,
          distanceKm,
        };
      }
    }
    return bestLocation;
  }, [locations, position]);

  const workspaceMetrics = useMemo(() => {
    const projectMetric = overview?.metrics?.find((metric) => metric.label === "Projects");
    const aiMetric = overview?.metrics?.find((metric) => metric.label === "AI Runs");
    return {
      projects: projectMetric?.value ?? String(projects.length),
      aiRuns: aiMetric?.value ?? String(predictions.length),
    };
  }, [overview, predictions.length, projects.length]);

  async function handleSaveBookmark(event) {
    event.preventDefault();

    const coordinates = parseCoordinatePair(bookmarkForm.latitude, bookmarkForm.longitude);
    if (!coordinates) {
      pushToast({ title: "Coordinates required", message: "Enter valid latitude and longitude values.", tone: "warning" });
      return;
    }

    try {
      await api.saveLocation({
        name: bookmarkForm.name.trim() || `Saved point (${coordinates.latitude.toFixed(4)}, ${coordinates.longitude.toFixed(4)})`,
        project_id: null,
        latitude: coordinates.latitude,
        longitude: coordinates.longitude,
        accuracy_meters: null,
        source: "manual",
        notes: "Saved from Field Tools.",
        metadata: {},
      });
      setBookmarkForm({ name: "", latitude: "", longitude: "" });
      await refresh();
      pushToast({ title: "Point saved", message: "The coordinate bookmark is now available across the app.", tone: "success" });
    } catch (error) {
      pushToast({ title: "Save failed", message: error.message, tone: "warning" });
    }
  }

  function useSelectedPointForBookmark() {
    if (!selectedLocation) {
      return;
    }
    setBookmarkForm((current) => ({
      ...current,
      name: current.name || selectedLocation.name || "Selected point",
      latitude: String(selectedLocation.latitude),
      longitude: String(selectedLocation.longitude),
    }));
  }

  function resolveRoutePoint(mode, locationId, latitude, longitude) {
    if (mode === "current") {
      return position
        ? {
            label: "Current location",
            latitude: position.latitude,
            longitude: position.longitude,
          }
        : null;
    }

    if (mode === "saved") {
      const location = locations.find((item) => String(item.id) === String(locationId));
      if (!location) {
        return null;
      }
      return {
        label: location.name,
        latitude: location.latitude,
        longitude: location.longitude,
      };
    }

    const coordinates = parseCoordinatePair(latitude, longitude);
    if (!coordinates) {
      return null;
    }
    return {
      label: "Manual origin",
      latitude: coordinates.latitude,
      longitude: coordinates.longitude,
    };
  }

  async function handleRoutePlan(event) {
    event.preventDefault();

    const origin = resolveRoutePoint(
      routeForm.originMode,
      routeForm.originLocationId,
      routeForm.originLatitude,
      routeForm.originLongitude,
    );
    const destinationLocation = locations.find((item) => String(item.id) === String(routeForm.destinationLocationId));

    if (!origin) {
      pushToast({ title: "Origin required", message: "Choose a valid route origin first.", tone: "warning" });
      return;
    }
    if (!destinationLocation) {
      pushToast({ title: "Destination required", message: "Choose a saved destination point.", tone: "warning" });
      return;
    }

    try {
      const [distanceResponse, routeResponse] = await Promise.all([
        api.calculateDistance({
          origin: { latitude: origin.latitude, longitude: origin.longitude },
          destination: {
            latitude: destinationLocation.latitude,
            longitude: destinationLocation.longitude,
          },
        }),
        api.buildRoute({
          waypoints: [
            origin,
            {
              label: destinationLocation.name,
              latitude: destinationLocation.latitude,
              longitude: destinationLocation.longitude,
            },
          ],
          profile: "driving",
        }),
      ]);

      setDistanceSummary(distanceResponse);
      setRouteSummary(routeResponse);
      setSelectedLocation(buildSelectedLocation(destinationLocation));
      pushToast({ title: "Route ready", message: "Distance and travel time are now visible on the map.", tone: "success" });
    } catch (error) {
      pushToast({ title: "Route failed", message: error.message, tone: "warning" });
    }
  }

  return (
    <PageShell
      eyebrow="Field Tools"
      title="Use live GIS tools, project monitoring, and saved-point actions from one page"
      description="This page replaces the old GIS upload workflow with working tools that help users understand and operate the app faster."
      actions={
        <div className="page-shell__actions">
          <Tag tone="accent">4 working features</Tag>
          <Tag tone="success">GIS + workspace tools</Tag>
        </div>
      }
    >
      <div className="workflow-grid">
        {featureCards.map((item) => {
          const Icon = item.icon;
          return (
            <article key={item.title} className="workflow-card workflow-card--icon">
              <div className="feature-icon-badge">
                <Icon size={20} />
              </div>
              <h3>{item.title}</h3>
              <p>{item.description}</p>
            </article>
          );
        })}
      </div>

      <div className="metric-grid">
        <MetricCard
          label="Saved points"
          value={String(locations.length)}
          note="Coordinate bookmarks available to the map and dashboard."
          tone="accent"
        />
        <MetricCard
          label="Projects"
          value={workspaceMetrics.projects}
          note="Tracked site studies in this workspace."
          tone="primary"
        />
        <MetricCard
          label="AI runs"
          value={workspaceMetrics.aiRuns}
          note="Recent site analyses stored in the system."
          tone="success"
        />
        <MetricCard
          label="Nearest site"
          value={nearestLocation ? `${nearestLocation.distanceKm.toFixed(2)} km` : "--"}
          note={nearestLocation ? nearestLocation.name : "Turn on browser location to compare nearby saved points."}
          tone="warning"
        />
      </div>

      <div className="analysis-layout">
        <div className="analysis-layout__main">
          <Panel
            title="Live route planner"
            description="Choose a current, saved, or manual origin and route to any saved site point."
            actions={
              <div className="stack-inline">
                <Button variant="ghost" onClick={locateOnce}>
                  Refresh live location
                </Button>
                {nearestLocation ? (
                  <Button
                    variant="secondary"
                    onClick={() =>
                      setRouteForm((current) => ({
                        ...current,
                        destinationLocationId: String(nearestLocation.id),
                      }))
                    }
                  >
                    Use nearest site
                  </Button>
                ) : null}
              </div>
            }
          >
            <form className="stack-form" onSubmit={handleRoutePlan}>
              <div className="split-fields">
                <Select label="Origin type" value={routeForm.originMode} onChange={(event) => setRouteForm((current) => ({ ...current, originMode: event.target.value }))}>
                  <option value="current">Current location</option>
                  <option value="saved">Saved point</option>
                  <option value="manual">Manual coordinates</option>
                </Select>

                <Select
                  label="Origin saved point"
                  value={routeForm.originLocationId}
                  onChange={(event) => setRouteForm((current) => ({ ...current, originLocationId: event.target.value }))}
                  disabled={routeForm.originMode !== "saved"}
                >
                  <option value="">Select origin</option>
                  {locations.map((location) => (
                    <option key={location.id} value={location.id}>
                      {location.name}
                    </option>
                  ))}
                </Select>

                <Select
                  label="Destination point"
                  value={routeForm.destinationLocationId}
                  onChange={(event) => setRouteForm((current) => ({ ...current, destinationLocationId: event.target.value }))}
                >
                  <option value="">Select destination</option>
                  {locations.map((location) => (
                    <option key={location.id} value={location.id}>
                      {location.name}
                    </option>
                  ))}
                </Select>
              </div>

              {routeForm.originMode === "manual" ? (
                <div className="split-fields">
                  <Input
                    label="Origin latitude"
                    value={routeForm.originLatitude}
                    onChange={(event) => setRouteForm((current) => ({ ...current, originLatitude: event.target.value }))}
                  />
                  <Input
                    label="Origin longitude"
                    value={routeForm.originLongitude}
                    onChange={(event) => setRouteForm((current) => ({ ...current, originLongitude: event.target.value }))}
                  />
                </div>
              ) : null}

              <div className="stack-inline">
                <Button type="submit">Plan route</Button>
              </div>
            </form>

            <div className="metric-grid">
              <MetricCard
                label="Distance"
                value={distanceSummary ? `${distanceSummary.distance_km.toFixed(2)} km` : "--"}
                note="Straight-line measurement between origin and destination."
                tone="accent"
              />
              <MetricCard
                label="Bearing"
                value={distanceSummary ? `${distanceSummary.bearing_degrees.toFixed(0)}°` : "--"}
                note="Direction from the selected origin."
                tone="primary"
              />
              <MetricCard
                label="Travel time"
                value={routeSummary ? `${routeSummary.estimated_duration_minutes.toFixed(1)} min` : "--"}
                note="Map service or fallback route estimate."
                tone="success"
              />
            </div>

            <div className="map-toolbar map-toolbar--compact">
              <span className="map-toolbar__status">
                {selectedLocation
                  ? `Selected point: ${selectedLocation.latitude.toFixed(4)}, ${selectedLocation.longitude.toFixed(4)}`
                  : "Click a saved point on the map to inspect or reuse it."}
              </span>
              <Select label="Map style" value={basemapKey} onChange={(event) => setBasemapKey(event.target.value)}>
                {Object.entries(config?.map_styles ?? {}).map(([key, style]) => (
                  <option key={key} value={key}>
                    {style.name}
                  </option>
                ))}
              </Select>
            </div>

            <Suspense fallback={<div className="map-shell map-shell--loading">Loading tools map...</div>}>
              <MapView
                mapStyles={config?.map_styles}
                basemapKey={basemapKey}
                defaultView={config?.default_view}
                currentPosition={position}
                selectedLocation={selectedLocation}
                savedLocationsGeoJson={locationsGeoJson}
                routeGeoJson={routeSummary?.geojson ?? null}
                overlayGeoJson={emptyGeoJson}
                geofenceGeoJson={emptyGeoJson}
                drawnPolygonGeoJson={emptyGeoJson}
                draftGeoJson={emptyGeoJson}
                heatmapEnabled={false}
                onMapClick={(location) => {
                  const nextLocation = buildSelectedLocation(location);
                  setSelectedLocation(nextLocation);
                  setBookmarkForm((current) => ({
                    ...current,
                    latitude: String(nextLocation.latitude),
                    longitude: String(nextLocation.longitude),
                    name: current.name || nextLocation.name,
                  }));
                }}
                onSavedLocationSelect={(location) => {
                  const nextLocation = buildSelectedLocation(location);
                  setSelectedLocation(nextLocation);
                  setRouteForm((current) => ({
                    ...current,
                    destinationLocationId: String(location.id ?? ""),
                  }));
                }}
              />
            </Suspense>
          </Panel>
        </div>

        <div className="analysis-layout__side">
          <Panel title="Quick coordinate save" description="Save a point from typed coordinates or the selected map point.">
            <form className="stack-form" onSubmit={handleSaveBookmark}>
              <Input
                label="Point name"
                value={bookmarkForm.name}
                onChange={(event) => setBookmarkForm((current) => ({ ...current, name: event.target.value }))}
                hint="Example: North slope test point"
              />
              <div className="split-fields">
                <Input
                  label="Latitude"
                  value={bookmarkForm.latitude}
                  onChange={(event) => setBookmarkForm((current) => ({ ...current, latitude: event.target.value }))}
                />
                <Input
                  label="Longitude"
                  value={bookmarkForm.longitude}
                  onChange={(event) => setBookmarkForm((current) => ({ ...current, longitude: event.target.value }))}
                />
              </div>
              <div className="stack-inline">
                <Button type="button" variant="ghost" onClick={useSelectedPointForBookmark} disabled={!selectedLocation}>
                  Use selected map point
                </Button>
                <Button type="submit">Save point</Button>
              </div>
            </form>
          </Panel>

          <Panel title="Nearest site finder" description="See the closest saved point from the live browser location.">
            {nearestLocation ? (
              <div className="helper-list">
                <div className="helper-note">
                  <strong>{nearestLocation.name}</strong>
                  <p>
                    {nearestLocation.latitude.toFixed(4)}, {nearestLocation.longitude.toFixed(4)}
                  </p>
                  <p>{nearestLocation.distanceKm.toFixed(2)} km from your current location.</p>
                </div>
                <div className="stack-inline">
                  <Button
                    variant="secondary"
                    onClick={() => {
                      setSelectedLocation(buildSelectedLocation(nearestLocation));
                      setRouteForm((current) => ({
                        ...current,
                        destinationLocationId: String(nearestLocation.id),
                      }));
                    }}
                  >
                    Use this site
                  </Button>
                </div>
              </div>
            ) : (
              <EmptyState title="Nearest site unavailable" description="Allow browser location and save at least one point to activate this feature." />
            )}
          </Panel>
        </div>
      </div>

      <div className="dashboard-grid dashboard-grid--wide">
        <Panel title="Project monitor" description="A quick app feature for checking project health without opening each page.">
          {projects.length ? (
            <div className="portfolio-grid">
              {projects.map((project) => (
                <article key={project.id} className="portfolio-card">
                  <div className="portfolio-card__header">
                    <h3>{project.name}</h3>
                    <Tag tone="accent">{project.status}</Tag>
                  </div>
                  <p>{project.description || "No description yet."}</p>
                  <div className="portfolio-card__meta">
                    <span>Risk: {project.risk_level || "n/a"}</span>
                    <span>Suitability: {project.latest_suitability?.toFixed?.(2) ?? "n/a"}</span>
                  </div>
                </article>
              ))}
            </div>
          ) : (
            <EmptyState title="No projects yet" description="Create a project in the Projects page to activate the monitor view." />
          )}
        </Panel>

        <Panel title="Workspace radar" description="Recent AI activity and risk signals from the current workspace.">
          <div className="stack-copy">
            <div className="stack-inline">
              <Tag tone="success">
                <Sparkles size={14} />
                AI activity
              </Tag>
              <Tag tone="accent">
                <FolderSearch size={14} />
                Workspace view
              </Tag>
            </div>
            <p>{overview?.ai_summary || "Run site analysis to build recent workspace insight."}</p>
          </div>

          {overview?.risk_distribution?.length ? (
            <div className="risk-bars">
              {overview.risk_distribution.map((item) => (
                <div key={item.label} className="risk-bars__row">
                  <div className="risk-bars__meta">
                    <strong>{item.label}</strong>
                    <span>{item.total}</span>
                  </div>
                  <div className="risk-bars__track">
                    <div className="risk-bars__fill" style={{ width: `${Math.min(item.total * 16, 100)}%` }} />
                  </div>
                </div>
              ))}
            </div>
          ) : null}

          {overview?.recent_activity?.length ? (
            <div className="activity-list">
              {overview.recent_activity.map((item) => (
                <div key={`${item.title}-${item.timestamp}`} className="activity-list__item">
                  <strong>{item.title}</strong>
                  <span>{item.subtitle}</span>
                </div>
              ))}
            </div>
          ) : (
            <EmptyState title="No activity yet" description="Once users save points and run analyses, workspace activity will appear here." />
          )}
        </Panel>
      </div>
    </PageShell>
  );
}
