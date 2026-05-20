import { useEffect, useEffectEvent, useRef } from "react";
import maplibregl from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";

const EMPTY_FEATURE_COLLECTION = {
  type: "FeatureCollection",
  features: [],
};

function createMarkerElement(className) {
  const marker = document.createElement("div");
  marker.className = `map-marker ${className}`;
  return marker;
}

function buildRasterStyle(mapStyles, basemapKey) {
  const style = mapStyles?.[basemapKey] ?? mapStyles?.street;
  if (!style) {
    return {
      version: 8,
      sources: {},
      layers: [],
    };
  }

  return {
    version: 8,
    sources: {
      "base-map": {
        type: style.type ?? "raster",
        tiles: [style.tile_url],
        tileSize: 256,
        attribution: style.attribution,
      },
    },
    layers: [
      {
        id: "base-map",
        type: "raster",
        source: "base-map",
      },
    ],
  };
}

function ensureSource(map, id, data, options = {}) {
  const source = map.getSource(id);
  if (source) {
    source.setData(data);
    return;
  }

  map.addSource(id, {
    type: "geojson",
    data,
    ...options,
  });
}

function addOrUpdateLayers(map, { heatmapEnabled }) {
  if (!map.getLayer("saved-location-heat")) {
    map.addLayer({
      id: "saved-location-heat",
      type: "heatmap",
      source: "heat-source",
      maxzoom: 14,
      paint: {
        "heatmap-weight": 1,
        "heatmap-intensity": ["interpolate", ["linear"], ["zoom"], 0, 0.6, 14, 1.1],
        "heatmap-radius": ["interpolate", ["linear"], ["zoom"], 0, 12, 14, 28],
        "heatmap-opacity": heatmapEnabled ? 0.72 : 0,
        "heatmap-color": [
          "interpolate",
          ["linear"],
          ["heatmap-density"],
          0,
          "rgba(6,17,28,0)",
          0.25,
          "#1dd6d3",
          0.5,
          "#5ee595",
          0.75,
          "#f9c74f",
          1,
          "#ff7d57",
        ],
      },
    });
  }

  if (!map.getLayer("saved-location-clusters")) {
    map.addLayer({
      id: "saved-location-clusters",
      type: "circle",
      source: "saved-locations",
      filter: ["has", "point_count"],
      paint: {
        "circle-color": ["step", ["get", "point_count"], "#3fe0db", 15, "#2caad0", 50, "#0d2238"],
        "circle-radius": ["step", ["get", "point_count"], 18, 15, 24, 50, 30],
        "circle-opacity": 0.84,
      },
    });
  }

  if (!map.getLayer("saved-location-cluster-count")) {
    map.addLayer({
      id: "saved-location-cluster-count",
      type: "symbol",
      source: "saved-locations",
      filter: ["has", "point_count"],
      layout: {
        "text-field": "{point_count_abbreviated}",
        "text-font": ["Open Sans Bold"],
        "text-size": 12,
      },
      paint: {
        "text-color": "#ffffff",
      },
    });
  }

  if (!map.getLayer("saved-location-points")) {
    map.addLayer({
      id: "saved-location-points",
      type: "circle",
      source: "saved-locations",
      filter: ["!", ["has", "point_count"]],
      paint: {
        "circle-radius": 7,
        "circle-color": "#f6b25a",
        "circle-stroke-width": 2,
        "circle-stroke-color": "#ffffff",
      },
    });
  }

  if (!map.getLayer("route-line")) {
    map.addLayer({
      id: "route-line",
      type: "line",
      source: "route-source",
      paint: {
        "line-color": "#73f0d7",
        "line-width": 4,
        "line-opacity": 0.88,
      },
    });
  }

  if (!map.getLayer("overlay-fill")) {
    map.addLayer({
      id: "overlay-fill",
      type: "fill",
      source: "overlay-source",
      filter: ["==", ["geometry-type"], "Polygon"],
      paint: {
        "fill-color": "#6a93ff",
        "fill-opacity": 0.16,
      },
    });
  }

  if (!map.getLayer("overlay-line")) {
    map.addLayer({
      id: "overlay-line",
      type: "line",
      source: "overlay-source",
      filter: ["in", ["geometry-type"], ["literal", ["LineString", "MultiLineString", "Polygon", "MultiPolygon"]]],
      paint: {
        "line-color": "#7bc7ff",
        "line-width": 2.6,
      },
    });
  }

  if (!map.getLayer("overlay-point")) {
    map.addLayer({
      id: "overlay-point",
      type: "circle",
      source: "overlay-source",
      filter: ["in", ["geometry-type"], ["literal", ["Point", "MultiPoint"]]],
      paint: {
        "circle-radius": 5,
        "circle-color": "#b7ff7c",
        "circle-stroke-width": 1.5,
        "circle-stroke-color": "#ffffff",
      },
    });
  }

  if (!map.getLayer("geofence-fill")) {
    map.addLayer({
      id: "geofence-fill",
      type: "fill",
      source: "geofence-source",
      filter: ["==", ["geometry-type"], "Polygon"],
      paint: {
        "fill-color": "#ff8a5b",
        "fill-opacity": 0.12,
      },
    });
  }

  if (!map.getLayer("geofence-outline")) {
    map.addLayer({
      id: "geofence-outline",
      type: "line",
      source: "geofence-source",
      paint: {
        "line-color": "#ff8a5b",
        "line-width": 2.6,
      },
    });
  }

  if (!map.getLayer("drawn-polygon-fill")) {
    map.addLayer({
      id: "drawn-polygon-fill",
      type: "fill",
      source: "drawn-polygon-source",
      paint: {
        "fill-color": "#52d8a4",
        "fill-opacity": 0.14,
      },
    });
  }

  if (!map.getLayer("drawn-polygon-outline")) {
    map.addLayer({
      id: "drawn-polygon-outline",
      type: "line",
      source: "drawn-polygon-source",
      paint: {
        "line-color": "#52d8a4",
        "line-width": 2.4,
      },
    });
  }

  if (!map.getLayer("draft-geometry-line")) {
    map.addLayer({
      id: "draft-geometry-line",
      type: "line",
      source: "draft-source",
      paint: {
        "line-color": "#f6b25a",
        "line-width": 2.4,
        "line-dasharray": [1.5, 1.1],
      },
    });
  }

  if (!map.getLayer("draft-geometry-point")) {
    map.addLayer({
      id: "draft-geometry-point",
      type: "circle",
      source: "draft-source",
      paint: {
        "circle-radius": 5,
        "circle-color": "#f6b25a",
        "circle-stroke-width": 1.5,
        "circle-stroke-color": "#ffffff",
      },
    });
  }

  if (map.getLayer("saved-location-heat")) {
    map.setPaintProperty("saved-location-heat", "heatmap-opacity", heatmapEnabled ? 0.72 : 0);
  }
}

function syncMapState(map, props) {
  ensureSource(map, "saved-locations", props.savedLocationsGeoJson ?? EMPTY_FEATURE_COLLECTION, {
    cluster: true,
    clusterMaxZoom: 12,
    clusterRadius: 52,
  });
  ensureSource(map, "heat-source", props.savedLocationsGeoJson ?? EMPTY_FEATURE_COLLECTION);
  ensureSource(map, "route-source", props.routeGeoJson ?? EMPTY_FEATURE_COLLECTION);
  ensureSource(map, "overlay-source", props.overlayGeoJson ?? EMPTY_FEATURE_COLLECTION);
  ensureSource(map, "geofence-source", props.geofenceGeoJson ?? EMPTY_FEATURE_COLLECTION);
  ensureSource(map, "drawn-polygon-source", props.drawnPolygonGeoJson ?? EMPTY_FEATURE_COLLECTION);
  ensureSource(map, "draft-source", props.draftGeoJson ?? EMPTY_FEATURE_COLLECTION);
  addOrUpdateLayers(map, { heatmapEnabled: props.heatmapEnabled });
}

export default function MapView({
  mapStyles,
  basemapKey,
  defaultView,
  currentPosition,
  selectedLocation,
  savedLocationsGeoJson,
  routeGeoJson,
  overlayGeoJson,
  geofenceGeoJson,
  drawnPolygonGeoJson,
  draftGeoJson,
  heatmapEnabled = true,
  drawMode = false,
  onMapClick,
  onDrawPoint,
  onSavedLocationSelect,
}) {
  const containerRef = useRef(null);
  const mapRef = useRef(null);
  const currentMarkerRef = useRef(null);
  const selectedMarkerRef = useRef(null);
  const basemapRef = useRef("");
  const propsRef = useRef({});

  propsRef.current = {
    savedLocationsGeoJson,
    routeGeoJson,
    overlayGeoJson,
    geofenceGeoJson,
    drawnPolygonGeoJson,
    draftGeoJson,
    heatmapEnabled,
  };

  const handleSavedLocationClick = useEffectEvent((feature) => {
    const properties = feature.properties ?? {};
    const [longitude, latitude] = feature.geometry.coordinates;
    onSavedLocationSelect?.({
      id: Number(properties.id),
      name: properties.name,
      label: properties.name,
      latitude,
      longitude,
      source: properties.source,
      notes: properties.notes,
      accuracy_meters: properties.accuracy_meters,
      project_id: properties.project_id,
    });
  });

  const handleMapClick = useEffectEvent((event) => {
    const map = mapRef.current;
    if (!map) {
      return;
    }

    if (map.getLayer("saved-location-clusters")) {
      const clusterFeature = map.queryRenderedFeatures(event.point, { layers: ["saved-location-clusters"] })[0];
      if (clusterFeature) {
        const source = map.getSource("saved-locations");
        if (source?.getClusterExpansionZoom) {
          source.getClusterExpansionZoom(clusterFeature.properties.cluster_id, (error, zoom) => {
            if (!error) {
              map.easeTo({
                center: clusterFeature.geometry.coordinates,
                zoom,
              });
            }
          });
        }
        return;
      }
    }

    if (map.getLayer("saved-location-points")) {
      const pointFeature = map.queryRenderedFeatures(event.point, { layers: ["saved-location-points"] })[0];
      if (pointFeature) {
        handleSavedLocationClick(pointFeature);
        return;
      }
    }

    const location = {
      latitude: Number(event.lngLat.lat.toFixed(6)),
      longitude: Number(event.lngLat.lng.toFixed(6)),
    };
    if (drawMode) {
      onDrawPoint?.(location);
      return;
    }
    onMapClick?.(location);
  });

  useEffect(() => {
    if (!containerRef.current || mapRef.current || !defaultView) {
      return undefined;
    }

    const map = new maplibregl.Map({
      container: containerRef.current,
      style: buildRasterStyle(mapStyles, basemapKey),
      center: [defaultView.longitude, defaultView.latitude],
      zoom: defaultView.zoom,
      attributionControl: false,
    });

    basemapRef.current = basemapKey;
    mapRef.current = map;
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
    map.addControl(new maplibregl.AttributionControl({ compact: true }));

    const sync = () => {
      syncMapState(map, propsRef.current);
    };

    map.on("load", sync);
    map.on("style.load", sync);
    map.on("click", handleMapClick);

    return () => {
      currentMarkerRef.current?.remove();
      selectedMarkerRef.current?.remove();
      map.remove();
      mapRef.current = null;
    };
  }, [defaultView]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) {
      return;
    }

    if (basemapRef.current !== basemapKey) {
      basemapRef.current = basemapKey;
      map.setStyle(buildRasterStyle(mapStyles, basemapKey));
    }
  }, [basemapKey, mapStyles]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map?.isStyleLoaded()) {
      return;
    }

    syncMapState(map, propsRef.current);
  }, [savedLocationsGeoJson, routeGeoJson, overlayGeoJson, geofenceGeoJson, drawnPolygonGeoJson, draftGeoJson, heatmapEnabled]);

  useEffect(() => {
    if (!mapRef.current) {
      return;
    }

    if (!currentPosition) {
      currentMarkerRef.current?.remove();
      currentMarkerRef.current = null;
      return;
    }

    if (!currentMarkerRef.current) {
      currentMarkerRef.current = new maplibregl.Marker({
        element: createMarkerElement("map-marker--current"),
      })
        .setLngLat([currentPosition.longitude, currentPosition.latitude])
        .setPopup(new maplibregl.Popup({ offset: 14 }).setHTML("<strong>Live location</strong>"))
        .addTo(mapRef.current);
    } else {
      currentMarkerRef.current.setLngLat([currentPosition.longitude, currentPosition.latitude]);
    }
  }, [currentPosition]);

  useEffect(() => {
    if (!mapRef.current) {
      return;
    }

    if (!selectedLocation) {
      selectedMarkerRef.current?.remove();
      selectedMarkerRef.current = null;
      return;
    }

    if (!selectedMarkerRef.current) {
      selectedMarkerRef.current = new maplibregl.Marker({
        element: createMarkerElement("map-marker--selected"),
      })
        .setLngLat([selectedLocation.longitude, selectedLocation.latitude])
        .addTo(mapRef.current);
    } else {
      selectedMarkerRef.current.setLngLat([selectedLocation.longitude, selectedLocation.latitude]);
    }

    mapRef.current.easeTo({
      center: [selectedLocation.longitude, selectedLocation.latitude],
      duration: 800,
      zoom: Math.max(mapRef.current.getZoom(), 11),
    });
  }, [selectedLocation]);

  return <div ref={containerRef} className="map-shell" />;
}
