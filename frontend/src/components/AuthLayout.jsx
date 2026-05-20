import { MapPinned, Shield, Sparkles } from "lucide-react";
import { Link } from "react-router-dom";

export function AuthLayout({ eyebrow, title, description, panelTitle, panelDescription, children }) {
  return (
    <div className="auth-shell auth-shell--split">
      <section className="auth-hero">
        <div className="auth-hero__brand">
          <div className="sidebar__logo">GB</div>
          <div>
            <p className="sidebar__eyebrow">GeoBuild AI</p>
            <h1 className="sidebar__title">Soil & Site Analysis</h1>
          </div>
        </div>

        <p className="eyebrow">{eyebrow}</p>
        <h2 className="auth-hero__title">{title}</h2>
        <p className="auth-hero__copy">{description}</p>

        <div className="helper-list">
          <div className="helper-note">
            <strong>
              <Shield size={16} />
              Secure workspace access
            </strong>
            <p>Project data, saved points, and AI results stay tied to your account session.</p>
          </div>
          <div className="helper-note">
            <strong>
              <MapPinned size={16} />
              Map-first workflow
            </strong>
            <p>Use live coordinates, saved points, and route tools without leaving the app.</p>
          </div>
          <div className="helper-note">
            <strong>
              <Sparkles size={16} />
              Guided AI help
            </strong>
            <p>Run analysis first, then use the built-in AI help to explain the result clearly.</p>
          </div>
        </div>

        <p className="auth-links">
          <Link to="/">Back to home</Link>
        </p>
      </section>

      <section className="panel auth-panel">
        <div className="panel__header">
          <div>
            <h2 className="panel__title">{panelTitle}</h2>
            <p className="panel__description">{panelDescription}</p>
          </div>
        </div>
        {children}
      </section>
    </div>
  );
}
