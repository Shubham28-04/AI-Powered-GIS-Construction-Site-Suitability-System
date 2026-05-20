import { Link } from "react-router-dom";

import { Panel } from "../components/ui";

export function ContactPage() {
  return (
    <div className="marketing-shell marketing-shell--narrow">
      <div className="marketing-content">
        <Link to="/" className="back-link">
          ← Back to home
        </Link>
        <Panel title="Contact" description="Share feature ideas, deployment needs, or GIS workflow requirements.">
          <div className="stack-copy">
            <p>Email: team@geobuild-ai.local</p>
            <p>Support focus: implementation planning, deployment help, GIS data onboarding, and AI workflow tuning.</p>
            <p>This contact page is ready to be wired to your real portfolio or startup support channels.</p>
          </div>
        </Panel>
      </div>
    </div>
  );
}
