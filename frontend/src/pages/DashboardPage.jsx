import { lazy, Suspense, useDeferredValue, useEffect, useMemo, useState } from "react";
import { Bot, Sparkles } from "lucide-react";

import { Button, EmptyState, Input, MetricCard, PageShell, Panel, Select } from "../components/ui";
import { useToast } from "../contexts/ToastContext";
import { useGeolocation } from "../hooks/useGeolocation";
import { api } from "../lib/api";
import { buildFeatureCollection } from "../lib/geojson";

const MapView = lazy(() => import("../components/MapView"));

const workflowCards = [
  {
    title: "1. Upload one clear image",
    description: "Use one photo of the site surface or nearby terrain so the model can read the ground properly.",
  },
  {
    title: "2. Choose the site point",
    description: "Type coordinates, search a place, or click the map. The form updates as soon as the point is selected.",
  },
  {
    title: "3. Read the result",
    description: "Review soil type, risk, suitability, confidence, and the suggested safer building location.",
  },
];

const assistantPrompts = [
  "Explain the latest site result in simple words.",
  "What should I check next for this site?",
  "Is this site risky or relatively safer?",
  "Give me a short summary for this analysis.",
];

const initialPredictionForm = {
  imageFile: null,
  slope: "7",
  elevation: "150",
  rainfall: "120",
  latitude: "",
  longitude: "",
  locationName: "",
  persistLocation: true,
};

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

function parseCoordinateQuery(query) {
  const parts = query.split(",").map((part) => part.trim());
  if (parts.length !== 2) {
    return null;
  }
  return parseCoordinatePair(parts[0], parts[1]);
}

function buildLocationName(location) {
  return location.name || location.label || `Selected point (${location.latitude.toFixed(4)}, ${location.longitude.toFixed(4)})`;
}

function formatCoordinateValue(location) {
  if (!location) {
    return "--";
  }
  return `${location.latitude.toFixed(4)}, ${location.longitude.toFixed(4)}`;
}

function normalizePredictionPreview(prediction) {
  if (!prediction) {
    return null;
  }

  return {
    ...prediction,
    suggested_safe_building_location:
      prediction.suggested_safe_building_location || "Run a fresh analysis to see the suggested safer point.",
    placement_reason:
      prediction.placement_reason || "This result was loaded from saved history. Run a new analysis for the full point-by-point explanation.",
    uncertainty_note:
      prediction.uncertainty_note || "Use the confidence value as the quick reliability check for this saved result.",
  };
}

export function DashboardPage() {
  const { pushToast } = useToast();
  const [config, setConfig] = useState(null);
  const [locations, setLocations] = useState([]);
  const [locationsGeoJson, setLocationsGeoJson] = useState(buildFeatureCollection());
  const [recentPredictions, setRecentPredictions] = useState([]);
  const [selectedLocation, setSelectedLocation] = useState(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState([]);
  const [distanceSummary, setDistanceSummary] = useState(null);
  const [routeSummary, setRouteSummary] = useState(null);
  const [basemapKey, setBasemapKey] = useState("street");
  const [predictionForm, setPredictionForm] = useState(initialPredictionForm);
  const [predictionResult, setPredictionResult] = useState(null);
  const [predictionBusy, setPredictionBusy] = useState(false);
  const [assistantOpen, setAssistantOpen] = useState(false);
  const [assistantMessage, setAssistantMessage] = useState(assistantPrompts[0]);
  const [assistantReply, setAssistantReply] = useState(null);
  const [assistantBusy, setAssistantBusy] = useState(false);

  const deferredSearchQuery = useDeferredValue(searchQuery);
  const emptyGeoJson = useMemo(() => buildFeatureCollection(), []);
  const { position, tracking, error: geolocationError, locateOnce, startTracking, stopTracking } = useGeolocation();
  const imagePreviewUrl = useMemo(
    () => (predictionForm.imageFile ? URL.createObjectURL(predictionForm.imageFile) : ""),
    [predictionForm.imageFile],
  );

  useEffect(() => {
    locateOnce();
  }, []);

  useEffect(() => {
    return () => {
      if (imagePreviewUrl) {
        URL.revokeObjectURL(imagePreviewUrl);
      }
    };
  }, [imagePreviewUrl]);

  useEffect(() => {
    let active = true;

    async function bootstrap() {
      try {
        const [nextConfig, locationResponse, geoJsonResponse, predictionResponse] = await Promise.all([
          api.getConfig(),
          api.getLocations(100, 0),
          api.getLocationsGeoJson(500),
          api.getPredictions(6, 0),
        ]);
        if (!active) {
          return;
        }
        setConfig(nextConfig);
        setLocations(locationResponse.items);
        setLocationsGeoJson(geoJsonResponse);
        setRecentPredictions(predictionResponse.items);
        setPredictionResult(normalizePredictionPreview(predictionResponse.items[0] ?? null));
        setBasemapKey(Object.keys(nextConfig.map_styles ?? {})[0] ?? "street");
      } catch (error) {
        pushToast({ title: "Startup issue", message: error.message, tone: "warning" });
      }
    }

    bootstrap();
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    const trimmed = deferredSearchQuery.trim();
    const coordinateMatch = parseCoordinateQuery(trimmed);

    if (coordinateMatch) {
      const coordinateLocation = {
        ...coordinateMatch,
        name: `Coordinate point (${coordinateMatch.latitude.toFixed(4)}, ${coordinateMatch.longitude.toFixed(4)})`,
        label: `Coordinate point (${coordinateMatch.latitude.toFixed(4)}, ${coordinateMatch.longitude.toFixed(4)})`,
        source: "coordinate",
      };
      setSearchResults([coordinateLocation]);
      setSelectedLocation((current) => {
        if (
          current &&
          current.latitude === coordinateLocation.latitude &&
          current.longitude === coordinateLocation.longitude &&
          current.name === coordinateLocation.name
        ) {
          return current;
        }
        return coordinateLocation;
      });
      setPredictionForm((current) => ({
        ...current,
        latitude: String(coordinateLocation.latitude),
        longitude: String(coordinateLocation.longitude),
        locationName: current.locationName || coordinateLocation.name,
      }));
      return undefined;
    }

    if (trimmed.length < 2) {
      setSearchResults([]);
      return undefined;
    }

    const controller = new AbortController();
    api
      .searchLocations(trimmed, 6, controller.signal)
      .then((response) => {
        setSearchResults(response.items);
      })
      .catch((error) => {
        if (error.name !== "AbortError") {
          pushToast({ title: "Search failed", message: error.message, tone: "warning" });
        }
      });

    return () => controller.abort();
  }, [deferredSearchQuery]);

  useEffect(() => {
    const coordinates = parseCoordinatePair(predictionForm.latitude, predictionForm.longitude);
    if (!coordinates) {
      return;
    }

    setSelectedLocation((current) => {
      const nextName = predictionForm.locationName.trim() || current?.name || "Form coordinates";
      if (
        current &&
        current.latitude === coordinates.latitude &&
        current.longitude === coordinates.longitude &&
        current.name === nextName
      ) {
        return current;
      }
      return {
        ...coordinates,
        name: nextName,
        label: nextName,
        source: current?.source || "form",
      };
    });
  }, [predictionForm.latitude, predictionForm.longitude, predictionForm.locationName]);

  useEffect(() => {
    if (!position || !selectedLocation) {
      setDistanceSummary(null);
      setRouteSummary(null);
      return;
    }

    let active = true;
    Promise.all([
      api.calculateDistance({
        origin: { latitude: position.latitude, longitude: position.longitude },
        destination: {
          latitude: selectedLocation.latitude,
          longitude: selectedLocation.longitude,
        },
      }),
      api.buildRoute({
        waypoints: [
          { label: "Live location", latitude: position.latitude, longitude: position.longitude },
          {
            label: selectedLocation.name || "Pinned location",
            latitude: selectedLocation.latitude,
            longitude: selectedLocation.longitude,
          },
        ],
        profile: "driving",
      }),
    ])
      .then(([distance, route]) => {
        if (!active) {
          return;
        }
        setDistanceSummary(distance);
        setRouteSummary(route);
      })
      .catch((error) => {
        if (active) {
          pushToast({ title: "Route analysis failed", message: error.message, tone: "warning" });
        }
      });

    return () => {
      active = false;
    };
  }, [position, selectedLocation]);

  const liveTips = useMemo(() => {
    const tips = [];

    if (!predictionForm.imageFile && !predictionResult) {
      tips.push({
        title: "Start with a clear site image",
        description: "A bright and sharp surface photo usually improves the soil reading.",
      });
    }

    if (!parseCoordinatePair(predictionForm.latitude, predictionForm.longitude)) {
      tips.push({
        title: "Add coordinates once",
        description: "Type `latitude, longitude` in the map search or enter both fields to pin the site immediately.",
      });
    }

    if (selectedLocation) {
      tips.push({
        title: "Point is ready on the map",
        description: `The current analysis point is ${selectedLocation.latitude.toFixed(4)}, ${selectedLocation.longitude.toFixed(4)}.`,
      });
    }

    if (predictionResult) {
      tips.push({
        title: `${predictionResult.risk_level} risk detected`,
        description:
          predictionResult.risk_level === "High"
            ? "Recheck slope, rainfall, and drainage before using this point as the final building site."
            : "Use the suggested safe building location as the main review point for the site.",
      });

      if (predictionResult.confidence_score < 60) {
        tips.push({
          title: "Confidence is limited",
          description: "Try a clearer image or verify the terrain values for a stronger result.",
        });
      } else {
        tips.push({
          title: "Confidence is usable",
          description: `The latest result confidence is ${predictionResult.confidence_score.toFixed(2)}%.`,
        });
      }
    }

    if (distanceSummary && selectedLocation) {
      tips.push({
        title: "Distance is ready",
        description: `Your selected point is about ${distanceSummary.distance_km.toFixed(2)} km from the live location.`,
      });
    }

    if (!tips.length) {
      return [
        {
          title: "Choose a site point",
          description: "Use the map or type coordinates first, then run the analysis.",
        },
      ];
    }

    return tips.slice(0, 3);
  }, [distanceSummary, predictionForm.imageFile, predictionForm.latitude, predictionForm.longitude, predictionResult, selectedLocation]);

  async function refreshWorkspace() {
    const [locationResponse, geoJsonResponse, predictionResponse] = await Promise.all([
      api.getLocations(100, 0),
      api.getLocationsGeoJson(500),
      api.getPredictions(6, 0),
    ]);
    setLocations(locationResponse.items);
    setLocationsGeoJson(geoJsonResponse);
    setRecentPredictions(predictionResponse.items);
    if (predictionResponse.items.length) {
      setPredictionResult(normalizePredictionPreview(predictionResponse.items[0]));
    }
  }

  async function handleSaveLocation(payload) {
    try {
      await api.saveLocation(payload);
      await refreshWorkspace();
      pushToast({ title: "Location saved", message: "The point has been added to your workspace.", tone: "success" });
    } catch (error) {
      pushToast({ title: "Save failed", message: error.message, tone: "warning" });
    }
  }

  function handleMapSelection(location) {
    const normalizedLocation = {
      ...location,
      latitude: Number(Number(location.latitude).toFixed(6)),
      longitude: Number(Number(location.longitude).toFixed(6)),
      name: buildLocationName(location),
      source: location.source || "map",
    };

    setSelectedLocation(normalizedLocation);
    setPredictionForm((current) => ({
      ...current,
      latitude: String(normalizedLocation.latitude),
      longitude: String(normalizedLocation.longitude),
      locationName: current.locationName || normalizedLocation.name,
    }));
  }

  async function handlePredictionSubmit(event) {
    event.preventDefault();
    if (!predictionForm.imageFile) {
      pushToast({ title: "Image required", message: "Upload a site photo before running analysis.", tone: "warning" });
      return;
    }

    const formData = new FormData();
    formData.append("image", predictionForm.imageFile);
    formData.append("slope", predictionForm.slope);
    formData.append("elevation", predictionForm.elevation);
    formData.append("rainfall", predictionForm.rainfall);

    const coordinates = parseCoordinatePair(predictionForm.latitude, predictionForm.longitude);
    if (coordinates) {
      formData.append("latitude", String(coordinates.latitude));
      formData.append("longitude", String(coordinates.longitude));
    }

    if (predictionForm.locationName.trim()) {
      formData.append("location_name", predictionForm.locationName.trim());
    }
    formData.append("persist_location", String(predictionForm.persistLocation));

    setPredictionBusy(true);
    try {
      const response = await api.createPrediction(formData);
      setPredictionResult(normalizePredictionPreview(response));
      setAssistantOpen(false);
      setAssistantReply(null);
      setAssistantMessage(assistantPrompts[0]);
      await refreshWorkspace();
      pushToast({ title: "Analysis complete", message: "The site result is ready to review.", tone: "success" });
    } catch (error) {
      pushToast({ title: "Prediction failed", message: error.message, tone: "warning" });
    } finally {
      setPredictionBusy(false);
    }
  }

  async function runAssistantHelp(prompt = assistantMessage) {
    if (!predictionResult) {
      return;
    }

    const trimmedPrompt = prompt.trim();
    if (!trimmedPrompt) {
      pushToast({ title: "Question required", message: "Type a short AI help question first.", tone: "warning" });
      return;
    }

    setAssistantOpen(true);
    setAssistantMessage(trimmedPrompt);
    setAssistantBusy(true);
    try {
      const response = await api.assistantChat({
        message: trimmedPrompt,
        project_id: predictionResult.project_id ?? undefined,
      });
      setAssistantReply(response);
    } catch (error) {
      pushToast({ title: "AI help unavailable", message: error.message, tone: "warning" });
    } finally {
      setAssistantBusy(false);
    }
  }

  return (
    <PageShell
      eyebrow="Site Analysis"
      title="Analyze one site with a photo, terrain values, and a map point"
      description="Keep the workflow simple: upload the image, choose the site coordinates, and review the result."
      actions={
        <div className="page-shell__actions">
          <Button variant="ghost" onClick={locateOnce}>
            Refresh current location
          </Button>
          <Button variant={tracking ? "secondary" : "primary"} onClick={tracking ? stopTracking : startTracking}>
            {tracking ? "Stop live tracking" : "Start live tracking"}
          </Button>
        </div>
      }
    >
      <div className="workflow-grid">
        {workflowCards.map((item) => (
          <article key={item.title} className="workflow-card">
            <h3>{item.title}</h3>
            <p>{item.description}</p>
          </article>
        ))}
      </div>

      <div className="metric-grid">
        <MetricCard
          label="Current location"
          value={position ? `${position.latitude.toFixed(4)}, ${position.longitude.toFixed(4)}` : "--"}
          note={geolocationError || (tracking ? "Live tracking is active." : "Use current location if you want the browser GPS point.")}
          tone="primary"
        />
        <MetricCard
          label="Selected site point"
          value={formatCoordinateValue(selectedLocation)}
          note={selectedLocation ? buildLocationName(selectedLocation) : "Type coordinates or click the map to select the site."}
          tone="accent"
        />
        <MetricCard
          label="Distance to point"
          value={distanceSummary ? `${distanceSummary.distance_km.toFixed(2)} km` : "--"}
          note={selectedLocation ? "Measured from the live location." : "Distance appears after a site point is selected."}
          tone="warning"
        />
        <MetricCard
          label="Saved points"
          value={String(locations.length)}
          note={`${recentPredictions.length} recent analysis run(s) available.`}
          tone="success"
        />
      </div>

      <div className="analysis-layout">
        <div className="analysis-layout__main">
          <Panel title="Run site analysis" description="Upload the site image and enter the terrain values for the selected point.">
            <form className="stack-form" onSubmit={handlePredictionSubmit}>
              <label className="field">
                <span className="field__label">Site photo</span>
                <input
                  type="file"
                  accept="image/*"
                  onChange={(event) => setPredictionForm((current) => ({ ...current, imageFile: event.target.files?.[0] ?? null }))}
                  className="field__input field__input--file"
                />
                <span className="field__hint">Use one clear image of the visible surface or terrain.</span>
              </label>

              {imagePreviewUrl ? (
                <div className="image-preview-card">
                  <img src={imagePreviewUrl} alt="Selected site preview" className="image-preview-card__image" />
                  <div>
                    <strong>{predictionForm.imageFile?.name}</strong>
                    <p>This image is ready for the next analysis run.</p>
                  </div>
                </div>
              ) : null}

              <div className="split-fields">
                <Input
                  label="Slope"
                  type="number"
                  value={predictionForm.slope}
                  hint="Approximate slope in degrees."
                  onChange={(event) => setPredictionForm((current) => ({ ...current, slope: event.target.value }))}
                />
                <Input
                  label="Elevation"
                  type="number"
                  value={predictionForm.elevation}
                  hint="Elevation used with the image result."
                  onChange={(event) => setPredictionForm((current) => ({ ...current, elevation: event.target.value }))}
                />
                <Input
                  label="Rainfall"
                  type="number"
                  value={predictionForm.rainfall}
                  hint="Average rainfall for the site."
                  onChange={(event) => setPredictionForm((current) => ({ ...current, rainfall: event.target.value }))}
                />
              </div>

              <div className="split-fields">
                <Input
                  label="Latitude"
                  value={predictionForm.latitude}
                  onChange={(event) => setPredictionForm((current) => ({ ...current, latitude: event.target.value }))}
                />
                <Input
                  label="Longitude"
                  value={predictionForm.longitude}
                  onChange={(event) => setPredictionForm((current) => ({ ...current, longitude: event.target.value }))}
                />
                <Input
                  label="Location name"
                  value={predictionForm.locationName}
                  onChange={(event) => setPredictionForm((current) => ({ ...current, locationName: event.target.value }))}
                  hint="Optional label for the saved analysis point."
                />
              </div>

              <div className="stack-inline">
                <Button
                  type="button"
                  variant="ghost"
                  onClick={() =>
                    position &&
                    setPredictionForm((current) => ({
                      ...current,
                      latitude: String(position.latitude),
                      longitude: String(position.longitude),
                      locationName: current.locationName || "Current location",
                    }))
                  }
                >
                  Use current location
                </Button>
                <Button
                  type="button"
                  variant="ghost"
                  onClick={() => {
                    setPredictionForm((current) => ({
                      ...current,
                      latitude: "",
                      longitude: "",
                      locationName: "",
                    }));
                    setSelectedLocation(null);
                    setSearchQuery("");
                    setSearchResults([]);
                  }}
                >
                  Clear coordinates
                </Button>
                <label className="toggle-chip">
                  <input
                    type="checkbox"
                    checked={predictionForm.persistLocation}
                    onChange={(event) => setPredictionForm((current) => ({ ...current, persistLocation: event.target.checked }))}
                  />
                  Save this point
                </label>
              </div>

              <div className="stack-inline">
                <Button type="submit" disabled={predictionBusy}>
                  {predictionBusy ? "Running analysis..." : "Analyze site"}
                </Button>
              </div>
            </form>
          </Panel>

          <Panel
            title="Latest result"
            description="Read the latest site analysis and open AI help only when you need an explanation."
            actions={
              predictionResult ? (
                <Button
                  variant={assistantOpen ? "secondary" : "ghost"}
                  onClick={() => {
                    if (assistantOpen) {
                      setAssistantOpen(false);
                      return;
                    }
                    runAssistantHelp(assistantPrompts[0]);
                  }}
                >
                  <Bot size={16} />
                  {assistantOpen ? "Hide AI help" : "AI help"}
                </Button>
              ) : null
            }
          >
            {predictionResult ? (
              <>
                <div className="metric-grid">
                  <MetricCard label="Soil type" value={predictionResult.soil_type} note="Detected from the uploaded image." tone="accent" />
                  <MetricCard
                    label="Risk level"
                    value={predictionResult.risk_level}
                    note="Overall site risk from the latest run."
                    tone="warning"
                  />
                  <MetricCard
                    label="Suitability"
                    value={predictionResult.suitability_score.toFixed(2)}
                    note="Final construction suitability score."
                    tone="success"
                  />
                  <MetricCard
                    label="Confidence"
                    value={`${predictionResult.confidence_score.toFixed(2)}%`}
                    note="How strongly the model supports this result."
                    tone="primary"
                  />
                </div>

                <div className="result-summary">
                  <p>
                    <strong>Suggested safer location:</strong> {predictionResult.suggested_safe_building_location}
                  </p>
                  <p>{predictionResult.placement_reason}</p>
                  <p>
                    <strong>Uncertainty note:</strong> {predictionResult.uncertainty_note}
                  </p>
                </div>

                {assistantOpen ? (
                  <div className="stack-form">
                    <div className="assistant-banner">
                      <div className="assistant-banner__icon">
                        <Bot size={20} />
                      </div>
                      <div>
                        <strong>AI help for the latest result</strong>
                        <p>Ask for a simple explanation, next steps, risk summary, or a short review line.</p>
                      </div>
                    </div>
                    <Input
                      label="AI help question"
                      value={assistantMessage}
                      onChange={(event) => setAssistantMessage(event.target.value)}
                      hint="Ask about this latest uploaded result."
                    />
                    <div className="prompt-chip-grid">
                      {assistantPrompts.map((prompt) => (
                        <button key={prompt} type="button" className="prompt-chip" onClick={() => runAssistantHelp(prompt)}>
                          {prompt}
                        </button>
                      ))}
                    </div>
                    <div className="stack-inline">
                      <Button type="button" onClick={() => runAssistantHelp()}>
                        {assistantBusy ? "Thinking..." : "Ask AI help"}
                      </Button>
                    </div>

                    {assistantReply ? (
                      <div className="assistant-reply">
                        <div className="stack-inline">
                          <span className="assistant-chip">
                            <Sparkles size={14} />
                            AI answer
                          </span>
                        </div>
                        <p>{assistantReply.answer}</p>
                        {assistantReply.actions.length ? (
                          <ul className="plain-list">
                            {assistantReply.actions.map((action) => (
                              <li key={action}>{action}</li>
                            ))}
                          </ul>
                        ) : null}
                      </div>
                    ) : (
                      <EmptyState title="AI help is ready" description="Click a prompt above to explain the latest uploaded site result." />
                    )}
                  </div>
                ) : null}
              </>
            ) : (
              <EmptyState
                title="No analysis result yet"
                description="Upload a site image, select the point, and run the analysis to see the result."
              />
            )}
          </Panel>
        </div>

        <div className="analysis-layout__side">
          <Panel
            title="Map and coordinate helper"
            description="Type coordinates like `18.5204, 73.8567`, search a place, or click the map. The selected point updates the form immediately."
          >
            <div className="stack-form">
              <Input
                label="Search place or coordinates"
                value={searchQuery}
                hint="Example: 18.5204, 73.8567"
                onChange={(event) => setSearchQuery(event.target.value)}
                placeholder="Search a place or type latitude, longitude"
              />

              <div className="search-list">
                {searchResults.length ? (
                  searchResults.map((result) => (
                    <button
                      key={`${result.label}-${result.latitude}-${result.longitude}`}
                      type="button"
                      className="search-list__item"
                      onClick={() => handleMapSelection({ ...result, name: result.label, source: result.place_type || "search" })}
                    >
                      <strong>{result.label}</strong>
                      <span>
                        {result.latitude.toFixed(4)}, {result.longitude.toFixed(4)}
                      </span>
                    </button>
                  ))
                ) : (
                  <EmptyState title="No point selected yet" description="Search for a place, type coordinates, or click directly on the map." />
                )}
              </div>

              {selectedLocation ? (
                <div className="selected-location-card">
                  <strong>{buildLocationName(selectedLocation)}</strong>
                  <p>
                    {selectedLocation.latitude.toFixed(5)}, {selectedLocation.longitude.toFixed(5)}
                  </p>
                  <div className="stack-inline">
                    <Button
                      variant="secondary"
                      onClick={() =>
                        handleSaveLocation({
                          name: buildLocationName(selectedLocation),
                          project_id: null,
                          latitude: selectedLocation.latitude,
                          longitude: selectedLocation.longitude,
                          accuracy_meters: selectedLocation.accuracy_meters ?? null,
                          source: selectedLocation.source || "map",
                          notes: "Saved from the site analysis dashboard.",
                          metadata: {},
                        })
                      }
                    >
                      Save this point
                    </Button>
                  </div>
                </div>
              ) : null}

              <div className="map-toolbar map-toolbar--compact">
                <span className="map-toolbar__status">
                  {routeSummary
                    ? `Estimated travel time: ${routeSummary.estimated_duration_minutes.toFixed(1)} minutes`
                    : selectedLocation
                      ? "Point selected and ready for analysis."
                      : "Select a point to center the map and fill the form."}
                </span>
                <Select label="Map style" value={basemapKey} onChange={(event) => setBasemapKey(event.target.value)}>
                  {Object.entries(config?.map_styles ?? {}).map(([key, style]) => (
                    <option key={key} value={key}>
                      {style.name}
                    </option>
                  ))}
                </Select>
              </div>

              <Suspense fallback={<div className="map-shell map-shell--loading">Loading map...</div>}>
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
                  onMapClick={handleMapSelection}
                  onSavedLocationSelect={handleMapSelection}
                />
              </Suspense>
            </div>
          </Panel>

          <Panel title="Live tips" description="These tips update from the current image, coordinates, and latest analysis result.">
            <div className="helper-list">
              {liveTips.map((tip) => (
                <div key={tip.title} className="helper-note">
                  <strong>{tip.title}</strong>
                  <p>{tip.description}</p>
                </div>
              ))}
            </div>
          </Panel>
        </div>
      </div>
    </PageShell>
  );
}
