import { createContext, startTransition, useContext, useEffect, useMemo, useState } from "react";

import { api, storageKeys } from "../lib/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem(storageKeys.token) ?? "");
  const [user, setUser] = useState(() => {
    const raw = localStorage.getItem(storageKeys.user);
    return raw ? JSON.parse(raw) : null;
  });
  const [ready, setReady] = useState(false);

  useEffect(() => {
    let active = true;

    async function bootstrap() {
      if (!token) {
        setReady(true);
        return;
      }

      try {
        const profile = await api.getMe();
        if (!active) {
          return;
        }
        persistSession(token, profile);
      } catch {
        clearSession();
      } finally {
        if (active) {
          setReady(true);
        }
      }
    }

    bootstrap();
    return () => {
      active = false;
    };
  }, [token]);

  function persistSession(nextToken, nextUser) {
    localStorage.setItem(storageKeys.token, nextToken);
    localStorage.setItem(storageKeys.user, JSON.stringify(nextUser));
    startTransition(() => {
      setToken(nextToken);
      setUser(nextUser);
    });
  }

  function clearSession() {
    localStorage.removeItem(storageKeys.token);
    localStorage.removeItem(storageKeys.user);
    startTransition(() => {
      setToken("");
      setUser(null);
    });
  }

  const value = useMemo(
    () => ({
      ready,
      token,
      user,
      isAuthenticated: Boolean(token && user),
      isAdmin: user?.role === "admin",
      async login(payload) {
        const response = await api.login(payload);
        persistSession(response.access_token, response.user);
        return response;
      },
      async signup(payload) {
        const response = await api.signup(payload);
        persistSession(response.access_token, response.user);
        return response;
      },
      logout() {
        clearSession();
      },
      async forgotPassword(payload) {
        return api.forgotPassword(payload);
      },
      async resetPassword(payload) {
        return api.resetPassword(payload);
      },
      async refreshProfile() {
        const profile = await api.getMe();
        persistSession(token, profile);
        return profile;
      },
      async updateProfile(payload) {
        const updated = await api.updateProfile(payload);
        persistSession(token, updated);
        return updated;
      },
    }),
    [ready, token, user],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used inside AuthProvider.");
  }
  return context;
}
