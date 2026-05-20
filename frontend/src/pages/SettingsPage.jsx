import { Palette, Rocket, ShieldCheck } from "lucide-react";

import { Button, PageShell, Panel, Tag } from "../components/ui";
import { useTheme } from "../contexts/ThemeContext";

export function SettingsPage() {
  const { theme, toggleTheme } = useTheme();

  return (
    <PageShell
      eyebrow="Settings"
      title="Control workspace appearance and deployment guidance"
      description="Use settings for theme control and simple platform guidance instead of hidden technical notes."
    >
      <div className="dashboard-grid dashboard-grid--wide">
        <Panel title="Appearance" description="Switch the workspace theme for different review conditions.">
          <div className="helper-list">
            <div className="helper-note">
              <strong>
                <Palette size={16} />
                Current theme
              </strong>
              <p>
                <Tag tone="accent">{theme}</Tag>
              </p>
            </div>
            <div className="stack-inline">
              <Button onClick={toggleTheme}>Toggle theme</Button>
            </div>
          </div>
        </Panel>

        <Panel title="Deployment posture" description="Keep the app prepared for a practical web deployment.">
          <ul className="plain-list">
            <li>Frontend runs as a Vite build served by the backend in production.</li>
            <li>Backend runs with FastAPI and SQLite locally, but PostgreSQL is better for hosted deployment.</li>
            <li>Use environment variables for secrets, origins, and external provider tokens.</li>
          </ul>
        </Panel>
      </div>

      <div className="dashboard-grid dashboard-grid--wide">
        <Panel title="Workspace safety" description="These are the account and app settings that matter most for real usage.">
          <div className="helper-list">
            <div className="helper-note">
              <strong>
                <ShieldCheck size={16} />
                Account access
              </strong>
              <p>Only signed-in users can open the dashboard, saved points, and AI tools.</p>
            </div>
            <div className="helper-note">
              <strong>
                <Rocket size={16} />
                Railway ready
              </strong>
              <p>The backend and built frontend can be deployed together as one web service.</p>
            </div>
          </div>
        </Panel>
      </div>
    </PageShell>
  );
}
