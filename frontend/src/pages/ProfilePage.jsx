import { Mail, Shield, UserCircle2 } from "lucide-react";
import { useState } from "react";

import { Button, Input, MetricCard, PageShell, Panel, Tag } from "../components/ui";
import { useAuth } from "../contexts/AuthContext";
import { useToast } from "../contexts/ToastContext";

export function ProfilePage() {
  const { user, updateProfile } = useAuth();
  const { pushToast } = useToast();
  const [form, setForm] = useState({
    full_name: user?.full_name || "",
    company: user?.company || "",
  });

  async function handleSubmit(event) {
    event.preventDefault();
    try {
      await updateProfile(form);
      pushToast({ title: "Profile saved", message: "Your account profile has been updated.", tone: "success" });
    } catch (error) {
      pushToast({ title: "Profile update failed", message: error.message, tone: "warning" });
    }
  }

  return (
    <PageShell
      eyebrow="Account Profile"
      title="Manage your account details and workspace identity"
      description="Keep the user profile clean so project records and account access stay easy to understand."
    >
      <div className="metric-grid">
        <MetricCard label="Role" value={user?.role?.toUpperCase() || "--"} note="Current access level in the platform." tone="primary" />
        <MetricCard label="Email" value={user?.email || "--"} note="Primary account login email." tone="accent" />
        <MetricCard label="Company" value={user?.company || "--"} note="Organization shown in the workspace." tone="success" />
      </div>

      <div className="dashboard-grid dashboard-grid--wide">
        <Panel title="Profile details" description="These values are shown across the secured GIS workspace.">
          <form className="stack-form" onSubmit={handleSubmit}>
            <Input label="Full name" value={form.full_name} onChange={(event) => setForm((current) => ({ ...current, full_name: event.target.value }))} />
            <Input label="Company" value={form.company} onChange={(event) => setForm((current) => ({ ...current, company: event.target.value }))} />
            <Button type="submit">Save profile</Button>
          </form>
        </Panel>

        <Panel title="Account summary" description="A quick view of who is signed in and what this account can access.">
          <div className="helper-list">
            <div className="helper-note">
              <strong>
                <UserCircle2 size={16} />
                Signed in as {user?.full_name || "User"}
              </strong>
              <p>Use this page to keep the display name and company details current.</p>
            </div>
            <div className="helper-note">
              <strong>
                <Mail size={16} />
                {user?.email || "No email found"}
              </strong>
              <p>This email is used as the main account identity for login and reset flows.</p>
            </div>
            <div className="helper-note">
              <strong>
                <Shield size={16} />
                <Tag tone="accent">{user?.role || "user"}</Tag>
              </strong>
              <p>Role-based access controls decide which workspace and admin sections are visible.</p>
            </div>
          </div>
        </Panel>
      </div>
    </PageShell>
  );
}
