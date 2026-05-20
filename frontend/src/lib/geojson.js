const GEOJSON_TYPES = new Set([
  "Point",
  "MultiPoint",
  "LineString",
  "MultiLineString",
  "Polygon",
  "MultiPolygon",
  "GeometryCollection",
]);

export function parseGeoJsonInput(rawText) {
  if (!rawText.trim()) {
    throw new Error("Paste a GeoJSON object before applying the overlay.");
  }

  let parsed;
  try {
    parsed = JSON.parse(rawText);
  } catch {
    throw new Error("GeoJSON must be valid JSON.");
  }

  return normalizeGeoJson(parsed);
}

export function normalizeGeoJson(value) {
  if (!value || typeof value !== "object") {
    throw new Error("GeoJSON input must be an object.");
  }

  if (value.type === "FeatureCollection" && Array.isArray(value.features)) {
    return value;
  }

  if (value.type === "Feature" && value.geometry) {
    return {
      type: "FeatureCollection",
      features: [value],
    };
  }

  if (GEOJSON_TYPES.has(value.type)) {
    return {
      type: "FeatureCollection",
      features: [
        {
          type: "Feature",
          geometry: value,
          properties: {},
        },
      ],
    };
  }

  throw new Error("Unsupported GeoJSON type. Use a FeatureCollection, Feature, or geometry object.");
}

export function buildFeatureCollection(features = []) {
  return {
    type: "FeatureCollection",
    features,
  };
}

export function buildGeofenceGeoJson(geofences = []) {
  return buildFeatureCollection(
    geofences.map((geofence) => ({
      type: "Feature",
      geometry: geofence.geometry?.type ? geofence.geometry : geofence.geometry?.geometry ?? geofence.geometry,
      properties: {
        id: geofence.id,
        name: geofence.name,
        rule_kind: geofence.rule_kind,
        radius_meters: geofence.radius_meters,
      },
    })),
  );
}

export function buildPolygonFeature(points = []) {
  if (points.length < 3) {
    return buildFeatureCollection([]);
  }
  const coordinates = [...points.map((point) => [point.longitude, point.latitude]), [points[0].longitude, points[0].latitude]];
  return buildFeatureCollection([
    {
      type: "Feature",
      geometry: {
        type: "Polygon",
        coordinates: [coordinates],
      },
      properties: {
        source: "draw",
      },
    },
  ]);
}
