import { Link } from "react-router-dom";

import { Panel } from "../components/ui";

export function AboutPage() {
  return (
    <div className="marketing-shell marketing-shell--narrow">
      <div className="marketing-content">
        <Link to="/" className="back-link">
          ← Back to home
        </Link>
        <Panel
          title="About GeoBuild AI"
          description="A modern GIS + AI platform for site intelligence, risk analysis, and construction decision support."
        >
          <div className="stack-copy">
            <p>
              The platform combines secure project management, interactive mapping, GeoJSON workflows, live location
              tracking, spatial analytics, and lightweight AI recommendations tailored for construction planning.
            </p>
            <p>
              It preserves the original ML research direction around soil classification, terrain and rainfall fusion,
              AGIRE scoring, location ranking, and uncertainty-aware recommendations while packaging it into a real
              application architecture.
            </p>
          </div>
        </Panel>
      </div>
    </div>
  );
}
