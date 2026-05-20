import { useEffect, useState } from "react";

import { EmptyState, MetricCard, PageShell, Panel, Tag } from "../components/ui";
import { useToast } from "../contexts/ToastContext";
import { api } from "../lib/api";

export function AdminPage() {
  const { pushToast } = useToast();
  const [overview, setOverview] = useState(null);
  const [users, setUsers] = useState([]);

  useEffect(() => {
    let active = true;
    async function bootstrap() {
      try {
        const [overviewResponse, usersResponse] = await Promise.all([api.getAdminOverview(), api.getAdminUsers(200, 0)]);
        if (!active) {
          return;
        }
        setOverview(overviewResponse);
        setUsers(usersResponse.items);
      } catch (error) {
        pushToast({ title: "Admin data unavailable", message: error.message, tone: "warning" });
      }
    }
    bootstrap();
    return () => {
      active = false;
    };
  }, []);

  return (
    <PageShell
      eyebrow="Administration"
      title="Workspace governance and user oversight"
      description="Review global metrics, inspect active users, and monitor the broader platform footprint."
    >
      <div className="metric-grid">
        {(overview?.metrics ?? []).map((metric) => (
          <MetricCard key={metric.label} label={metric.label} value={metric.value} note={metric.note} tone={metric.tone} />
        ))}
      </div>

      <div className="dashboard-grid dashboard-grid--wide">
        <Panel title="Platform summary" description="Operational status from the admin perspective.">
          <div className="stack-copy">
            <p>{overview?.ai_summary || "Loading platform summary..."}</p>
            <div className="plain-list">
              {(overview?.risk_distribution ?? []).map((item) => (
                <div key={item.label} className="activity-list__item">
                  <strong>{item.label}</strong>
                  <span>{item.total} recent signal(s)</span>
                </div>
              ))}
            </div>
          </div>
        </Panel>

        <Panel title="Registered users" description="Users stored in the local platform database.">
          {users.length ? (
            <div className="table-shell">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Name</th>
                    <th>Email</th>
                    <th>Role</th>
                    <th>Company</th>
                    <th>Created</th>
                  </tr>
                </thead>
                <tbody>
                  {users.map((user) => (
                    <tr key={user.id}>
                      <td>{user.full_name}</td>
                      <td>{user.email}</td>
                      <td><Tag tone={user.role === "admin" ? "warning" : "accent"}>{user.role}</Tag></td>
                      <td>{user.company || "-"}</td>
                      <td>{new Date(user.created_at).toLocaleString()}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <EmptyState title="No users found" description="User accounts will appear here once registrations happen." />
          )}
        </Panel>
      </div>
    </PageShell>
  );
}
