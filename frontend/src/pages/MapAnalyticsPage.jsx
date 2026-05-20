import { lazy, Suspense, useEffect, useMemo, useState } from "react";
import * as turf from "@turf/turf";

import { Button, EmptyState, MetricCard, PageShell, Panel, Select } from "../components/ui";
import { useToast } from "../contexts/ToastContext";
import { useGeolocation } from "../hooks/useGeolocation";
import { api } from "../lib/api";
import { buildFeatureCollection, buildGeofenceGeoJson, buildPolygonFeature } from "../lib/geojson";

const MapView = lazy(() => import("../components/MapView"));

function buildDraftGeoJson(points) {
  if (!points.length) {
    return buildFeatureCollection();
  }

  const features = points.map((point, index) => ({
    type: "Feature",
    geometry: {
      type: "Point",
      coordinates: [point.longitude, point.latitude],
    },
    properties: {
      index,
    },
  }));

  if (points.length >= 2) {
    features.push({
      type: "Feature",
      geometry: {
        type: "LineString",
        coordinates: points.map((point) => [point.longitude, point.latitude]),
      },
      properties: {},
    });
  }

  return buildFeatureCollection(features);
}

function formatPointValue(point) {
  if (!point) {
    return "--";
  }
  return `${point.latitude.toFixed(4)}, ${point.longitude.toFixed(4)}`;
}

export function MapAnalyticsPage() {
  const { pushToast } = useToast();
  const [config, setConfig] = useState(null);
  const [projectId, setProjectId] = useState(null);
  const [projects, setProjects] = useState([]);
  const [locationsGeoJson, setLocationsGeoJson] = useState(buildFeatureCollection());
  const [layers, setLayers] = useState([]);
  const [selectedLayerId, setSelectedLayerId] = useState("");
  const [overlayGeoJson, setOverlayGeoJson] = useState(null);
  const [geofences, setGeofences] = useState([]);
  const [selectedLocation, setSelectedLocation] = useState(null);
  const [drawMode, setDrawMode] = useState(false);
  const [draftPoints, setDraftPoints] = useState([]);
  const [analysisPolygon, setAnalysisPolygon] = useState(buildFeatureCollection());
  const [analysisResult, setAnalysisResult] = useState(null);
  const [insightResult, setInsightResult] = useState(null);
  const [geofenceResult, setGeofenceResult] = useState([]);
  const [basemapKey, setBasemapKey] = useState("street");
  const { position, locateOnce } = useGeolocation();

  const geofenceGeoJson = useMemo(() => buildGeofenceGeoJson(geofences), [geofences]);
  const draftGeoJson = useMemo(() => buildDraftGeoJson(draftPoints), [draftPoints]);

  useEffect(() => {
    locateOnce();
  }, []);

  useEffect(() => {
    let active = true;

    async function bootstrap() {
      try {
        const [configResponse, projectResponse] = await Promise.all([api.getConfig(), api.getProjects(100, 0)]);
        if (!active) {
          return;
        }
        setConfig(configResponse);
        setProjects(projectResponse.items);
        setProjectId(projectResponse.items[0]?.id ?? null);
        setBasemapKey(Object.keys(configResponse.map_styles ?? {})[0] ?? "street");
      } catch (error) {
        pushToast({ title: "Map review unavailable", message: error.message, tone: "warning" });
      }
    }

    bootstrap();
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (!config) {
      return;
    }

    let active = true;

    async function loadWorkspace() {
      try {
        const [geoJsonResponse, layerResponse, geofenceResponse] = await Promise.all([
          api.getLocationsGeoJson(500, projectId ?? undefined),
          api.getLayers(projectId ?? undefined),
          api.getGeofences(projectId ?? undefined),
        ]);
        if (!active) {
          return;
        }
        setLocationsGeoJson(geoJsonResponse);
        setLayers(layerResponse.items);
        setGeofences(geofenceResponse.items);
        setSelectedLayerId(layerResponse.items[0] ? String(layerResponse.items[0].id) : "");
        setOverlayGeoJson(layerResponse.items[0]?.geojson ?? null);
      } catch (error) {
        pushToast({ title: "Workspace load failed", message: error.message, tone: "warning" });
      }
    }

    loadWorkspace();
    return () => {
      active = false;
    };
  }, [config, projectId]);

  useEffect(() => {
    const layer = layers.find((item) => String(item.id) === String(selectedLayerId));
    setOverlayGeoJson(layer?.geojson ?? null);
  }, [layers, selectedLayerId]);

  useEffect(() => {
    if (!selectedLocation) {
      return;
    }

    let active = true;

    api
      .mapInsights({
        project_id: projectId ?? undefined,
        selected_location: {
          latitude: selectedLocation.latitude,
          longitude: selectedLocation.longitude,
        },
        overlay_geojson: overlayGeoJson,
      })
      .then((response) => {
        if (active) {
          setInsightResult(response);
        }
      })
      .catch((error) => {
        if (active) {
          pushToast({ title: "Map insight failed", message: error.message, tone: "warning" });
        }
      });

    return () => {
      active = false;
    };
  }, [overlayGeoJson, projectId, selectedLocation]);

  const draftPreview = useMemo(() => {
    if (draftPoints.length < 3) {
      return { areaSqKm: 0, perimeterKm: 0 };
    }
    const poly = turf.polygon([
      [...draftPoints.map((point) => [point.longitude, point.latitude]), [draftPoints[0].longitude, draftPoints[0].latitude]],
    ]);
    return {
      areaSqKm: turf.area(poly) / 1_000_000,
      perimeterKm: turf.length(turf.lineString(poly.geometry.coordinates[0]), { units: "kilometers" }),
    };
  }, [draftPoints]);

  async function inspectPoint(point) {
    const normalizedPoint = {
      ...point,
      latitude: Number(Number(point.latitude).toFixed(6)),
      longitude: Number(Number(point.longitude).toFixed(6)),
      name: point.name || point.label || "Selected point",
      source: point.source || "map",
    };

    setSelectedLocation(normalizedPoint);

    try {
      const response = await api.evaluateGeofences({
        project_id: projectId ?? undefined,
        latitude: normalizedPoint.latitude,
        longitude: normalizedPoint.longitude,
      });
      setGeofenceResult(response);
    } catch (error) {
      pushToast({ title: "Zone check failed", message: error.message, tone: "warning" });
    }
  }

  async function finishPolygon() {
    if (draftPoints.length < 3) {
      pushToast({ title: "Area incomplete", message: "Add at least three points to review an area.", tone: "warning" });
      return;
    }

    const polygonGeoJson = buildPolygonFeature(draftPoints);
    setAnalysisPolygon(polygonGeoJson);
    setDrawMode(false);

    try {
      const response = await api.polygonAnalysis({
        project_id: projectId ?? undefined,
        geometry: polygonGeoJson.features[0],
      });
      setAnalysisResult(response);
    } catch (error) {
      pushToast({ title: "Area review failed", message: error.message, tone: "warning" });
    }
  }

  function clearReview() {
    setDraftPoints([]);
    setAnalysisPolygon(buildFeatureCollection());
    setAnalysisResult(null);
    setGeofenceResult([]);
    setInsightResult(null);
    setSelectedLocation(null);
    setDrawMode(false);
  }

  return (
    <PageShell
      eyebrow="Map Review"
      title="Check a site point on the map and draw an area only when needed"
      description="Click the map to inspect one location. Turn on draw mode only if you want area measurement."
      actions={
        <div className="stack-inline">
          <Button variant={drawMode ? "secondary" : "primary"} onClick={() => setDrawMode((current) => !current)}>
            {drawMode ? "Stop drawing" : "Draw area"}
          </Button>
          <Button variant="secondary" onClick={finishPolygon}>
            Finish area
          </Button>
          <Button variant="ghost" onClick={clearReview}>
            Clear review
          </Button>
        </div>
      }
    >
      <div className="metric-grid">
        <MetricCard
          label="Selected point"
          value={formatPointValue(selectedLocation)}
          note={selectedLocation ? selectedLocation.name || "Selected point" : "Click the map or a saved point."}
          tone="accent"
        />
        <MetricCard
          label="Draft area"
          value={`${draftPreview.areaSqKm.toFixed(2)} sq km`}
          note={drawMode ? "Draw mode is active." : "Area appears after you add three or more points."}
          tone="success"
        />
        <MetricCard
          label="Uploaded layers"
          value={String(layers.length)}
          note="Choose one layer if you want map context."
          tone="primary"
        />
        <MetricCard
          label="Monitoring zones"
          value={String(geofences.length)}
          note="These are checked against the selected point."
          tone="warning"
        />
      </div>

      <div className="analysis-layout">
        <div className="analysis-layout__main">
          <Panel
            title="Review map"
            description="Click to inspect a point. Saved points, uploaded layers, and monitoring zones stay visible on the same map."
            actions={
              <div className="stack-inline">
                {projects.length > 1 ? (
                  <Select label="Project" value={projectId ?? ""} onChange={(event) => setProjectId(Number(event.target.value) || null)}>
                    <option value="">All projects</option>
                    {projects.map((project) => (
                      <option key={project.id} value={project.id}>
                        {project.name}
                      </option>
                    ))}
                  </Select>
                ) : null}
                <Select label="Map style" value={basemapKey} onChange={(event) => setBasemapKey(event.target.value)}>
                  {Object.entries(config?.map_styles ?? {}).map(([key, style]) => (
                    <option key={key} value={key}>
                      {style.name}
                    </option>
                  ))}
                </Select>
                <Select label="Layer" value={selectedLayerId} onChange={(event) => setSelectedLayerId(event.target.value)}>
                  <option value="">None</option>
                  {layers.map((layer) => (
                    <option key={layer.id} value={layer.id}>
                      {layer.name}
                    </option>
                  ))}
                </Select>
              </div>
            }
          >
            <Suspense fallback={<div className="map-shell map-shell--loading">Loading map...</div>}>
              <MapView
                mapStyles={config?.map_styles}
                basemapKey={basemapKey}
                defaultView={config?.default_view}
                currentPosition={position}
                selectedLocation={selectedLocation}
                savedLocationsGeoJson={locationsGeoJson}
                routeGeoJson={null}
                overlayGeoJson={overlayGeoJson}
                geofenceGeoJson={geofenceGeoJson}
                drawnPolygonGeoJson={analysisPolygon}
                draftGeoJson={draftGeoJson}
                drawMode={drawMode}
                heatmapEnabled={false}
                onMapClick={(location) => {
                  if (drawMode) {
                    setDraftPoints((current) => [...current, location]);
                    return;
                  }
                  inspectPoint(location);
                }}
                onDrawPoint={(location) => setDraftPoints((current) => [...current, location])}
                onSavedLocationSelect={inspectPoint}
              />
            </Suspense>
          </Panel>
        </div>

        <div className="analysis-layout__side">
          <Panel title="Selected point review" description="This is the simplest way to understand one site point on the map.">
            {selectedLocation ? (
              <div className="stack-copy">
                <p>
                  <strong>Point:</strong> {selectedLocation.latitude.toFixed(5)}, {selectedLocation.longitude.toFixed(5)}
                </p>
                <p>
                  <strong>Source:</strong> {selectedLocation.source || "map"}
                </p>
                {insightResult ? (
                  <>
                    <p>
                      <strong>Map recommendation:</strong> {insightResult.recommendation}
                    </p>
                    <ul className="plain-list">
                      {insightResult.highlights.map((highlight) => (
                        <li key={highlight}>{highlight}</li>
                      ))}
                    </ul>
                  </>
                ) : null}

                {geofenceResult.length ? (
                  <div className="activity-list">
                    {geofenceResult.map((item) => (
                      <div key={item.geofence_id} className="activity-list__item">
                        <strong>{item.name}</strong>
                        <span>{item.is_inside ? `Inside ${item.rule_kind}` : "Outside zone"}</span>
                      </div>
                    ))}
                  </div>
                ) : (
                  <EmptyState title="No zone result yet" description="Click a point to check whether it falls inside any uploaded monitoring zone." />
                )}
              </div>
            ) : (
              <EmptyState title="No point selected yet" description="Click anywhere on the map to inspect that location." />
            )}
          </Panel>

          <Panel title="Area review" description="Use draw mode only when you want a boundary-based review.">
            <div className="stack-copy">
              <p>
                <strong>Draft points:</strong> {draftPoints.length}
              </p>
              <p>
                <strong>Preview area:</strong> {draftPreview.areaSqKm.toFixed(2)} sq km
              </p>
              <p>
                <strong>Preview perimeter:</strong> {draftPreview.perimeterKm.toFixed(2)} km
              </p>
            </div>

            {analysisResult ? (
              <div className="result-summary">
                <p>{analysisResult.summary}</p>
                <p>
                  <strong>Centroid:</strong> {analysisResult.centroid.latitude.toFixed(4)}, {analysisResult.centroid.longitude.toFixed(4)}
                </p>
                <p>
                  <strong>Tracked points inside:</strong> {analysisResult.intersecting_locations}
                </p>
              </div>
            ) : (
              <EmptyState title="No area review yet" description="Add at least three points and click Finish area when you want the polygon result." />
            )}
          </Panel>

          <Panel title="How to use map review" description="Keep this page simple and use it only after the main analysis.">
            <ul className="plain-list">
              <li>Click one point on the map to inspect it immediately.</li>
              <li>Choose an uploaded GIS layer if you want more local context.</li>
              <li>Use Draw area only when you need a site boundary or rough area estimate.</li>
            </ul>
          </Panel>
        </div>
      </div>
    </PageShell>
  );
}
