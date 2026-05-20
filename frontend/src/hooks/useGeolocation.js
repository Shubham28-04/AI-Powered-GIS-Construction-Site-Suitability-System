import { useEffect, useEffectEvent, useState } from "react";

function normalizePosition(position) {
  return {
    latitude: Number(position.coords.latitude.toFixed(6)),
    longitude: Number(position.coords.longitude.toFixed(6)),
    accuracy_meters: Number(position.coords.accuracy.toFixed(1)),
    timestamp: position.timestamp,
  };
}

export function useGeolocation() {
  const [position, setPosition] = useState(null);
  const [tracking, setTracking] = useState(false);
  const [error, setError] = useState("");
  const [requestNonce, setRequestNonce] = useState(0);

  const handleSuccess = useEffectEvent((geoPosition) => {
    setPosition(normalizePosition(geoPosition));
    setError("");
  });

  const handleFailure = useEffectEvent((geoError) => {
    setError(geoError.message || "Unable to access your location.");
    setTracking(false);
  });

  useEffect(() => {
    if (!requestNonce) {
      return undefined;
    }

    if (!navigator.geolocation) {
      setError("Geolocation is not supported in this browser.");
      return undefined;
    }

    navigator.geolocation.getCurrentPosition(handleSuccess, handleFailure, {
      enableHighAccuracy: true,
      timeout: 15000,
      maximumAge: 5000,
    });
    return undefined;
  }, [requestNonce]);

  useEffect(() => {
    if (!tracking) {
      return undefined;
    }

    if (!navigator.geolocation) {
      setError("Geolocation is not supported in this browser.");
      setTracking(false);
      return undefined;
    }

    const watchId = navigator.geolocation.watchPosition(handleSuccess, handleFailure, {
      enableHighAccuracy: true,
      timeout: 15000,
      maximumAge: 2500,
    });

    return () => navigator.geolocation.clearWatch(watchId);
  }, [tracking]);

  return {
    position,
    tracking,
    error,
    locateOnce() {
      setRequestNonce(Date.now());
    },
    startTracking() {
      setTracking(true);
      setRequestNonce(Date.now());
    },
    stopTracking() {
      setTracking(false);
    },
  };
}
