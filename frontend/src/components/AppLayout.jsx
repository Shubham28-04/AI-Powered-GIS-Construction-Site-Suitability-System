import {
  FolderKanban,
  Gauge,
  LogOut,
  Map,
  Route,
  Settings,
  ShieldCheck,
  SunMoon,
  UserCircle2,
} from "lucide-react";
import { NavLink, Outlet, useLocation } from "react-router-dom";

import { useAuth } from "../contexts/AuthContext";
import { useTheme } from "../contexts/ThemeContext";
import { Button, Tag } from "./ui";

const primaryNavigation = [
  { to: "/dashboard", label: "Dashboard", icon: Gauge },
  { to: "/dashboard/map-analytics", label: "Map Review", icon: Map },
  { to: "/dashboard/upload", label: "Field Tools", icon: Route },
];

const accountNavigation = [
  { to: "/dashboard/projects", label: "Projects", icon: FolderKanban },
  { to: "/dashboard/profile", label: "Profile", icon: UserCircle2 },
  { to: "/dashboard/settings", label: "Settings", icon: Settings },
];

export function AppLayout() {
  const { pathname } = useLocation();
  const { logout, user, isAdmin } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const pageLinks = [
    ...primaryNavigation,
    ...accountNavigation,
    { to: "/dashboard/admin", label: "Admin Panel", icon: ShieldCheck },
  ];
  const pageTitle =
    pageLinks
      .sort((left, right) => right.to.length - left.to.length)
      .find((item) => pathname === item.to || pathname.startsWith(`${item.to}/`))?.label ?? "Workspace";

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="sidebar__brand">
          <div className="sidebar__logo">GB</div>
          <div>
            <p className="sidebar__eyebrow">GeoBuild AI</p>
            <h1 className="sidebar__title">Soil & Site Analysis</h1>
          </div>
        </div>

        <nav className="sidebar__nav">
          {primaryNavigation.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) => `sidebar__link ${isActive ? "sidebar__link--active" : ""}`}
              >
                <Icon size={18} />
                <span>{item.label}</span>
              </NavLink>
            );
          })}

          <div className="sidebar__section-label">Account</div>
          {accountNavigation.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) => `sidebar__link ${isActive ? "sidebar__link--active" : ""}`}
              >
                <Icon size={18} />
                <span>{item.label}</span>
              </NavLink>
            );
          })}

          {isAdmin ? (
            <>
              <div className="sidebar__section-label">Admin</div>
              <NavLink to="/dashboard/admin" className={({ isActive }) => `sidebar__link ${isActive ? "sidebar__link--active" : ""}`}>
                <ShieldCheck size={18} />
                <span>Admin Panel</span>
              </NavLink>
            </>
          ) : null}
        </nav>

        <div className="sidebar__footer">
          <p className="sidebar__footer-title">{user?.full_name || "Workspace user"}</p>
          <p className="sidebar__footer-copy">{user?.company || "GeoBuild AI workspace"}</p>
        </div>
      </aside>

      <div className="app-shell__content">
        <header className="topbar">
          <div>
            <p className="eyebrow">Project Workspace</p>
            <h2 className="topbar__title">{pageTitle}</h2>
          </div>
          <div className="topbar__actions">
            <Tag tone="success">{user?.role?.toUpperCase()}</Tag>
            <Button variant="ghost" onClick={toggleTheme}>
              <SunMoon size={16} />
              {theme === "dark" ? "Light mode" : "Dark mode"}
            </Button>
            <Button variant="secondary" onClick={logout}>
              <LogOut size={16} />
              Sign out
            </Button>
          </div>
        </header>
        <main className="app-shell__main">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
