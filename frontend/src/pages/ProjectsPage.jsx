import { useEffect, useState } from "react";

import { Button, EmptyState, Input, PageShell, Panel, Select, Tag, Textarea } from "../components/ui";
import { useToast } from "../contexts/ToastContext";
import { api } from "../lib/api";

const initialForm = {
  name: "",
  description: "",
  status: "draft",
  latitude: "",
  longitude: "",
};

export function ProjectsPage() {
  const { pushToast } = useToast();
  const [projects, setProjects] = useState([]);
  const [selectedProjectId, setSelectedProjectId] = useState("");
  const [form, setForm] = useState(initialForm);

  useEffect(() => {
    refresh();
  }, []);

  async function refresh() {
    try {
      const response = await api.getProjects(100, 0);
      setProjects(response.items);
    } catch (error) {
      pushToast({ title: "Projects unavailable", message: error.message, tone: "warning" });
    }
  }

  useEffect(() => {
    const project = projects.find((item) => String(item.id) === String(selectedProjectId));
    if (!project) {
      setForm(initialForm);
      return;
    }
    setForm({
      name: project.name,
      description: project.description || "",
      status: project.status,
      latitude: project.latitude ?? "",
      longitude: project.longitude ?? "",
    });
  }, [selectedProjectId, projects]);

  async function handleCreate(event) {
    event.preventDefault();
    try {
      await api.createProject({
        ...form,
        latitude: form.latitude ? Number(form.latitude) : null,
        longitude: form.longitude ? Number(form.longitude) : null,
      });
      await refresh();
      setForm(initialForm);
      pushToast({ title: "Project created", message: "The workspace now has a new tracked project.", tone: "success" });
    } catch (error) {
      pushToast({ title: "Create failed", message: error.message, tone: "warning" });
    }
  }

  async function handleUpdate(event) {
    event.preventDefault();
    if (!selectedProjectId) {
      return;
    }
    try {
      await api.updateProject(selectedProjectId, {
        ...form,
        latitude: form.latitude ? Number(form.latitude) : null,
        longitude: form.longitude ? Number(form.longitude) : null,
      });
      await refresh();
      pushToast({ title: "Project updated", message: "The project metadata has been refreshed.", tone: "success" });
    } catch (error) {
      pushToast({ title: "Update failed", message: error.message, tone: "warning" });
    }
  }

  return (
    <PageShell
      eyebrow="Project Portfolio"
      title="Manage saved GIS projects and site studies"
      description="Each project can own saved locations, layers, geofences, and AI prediction history."
    >
      <div className="dashboard-grid dashboard-grid--wide">
        <Panel title="Create project" description="Start a new GIS AI workspace for a site investigation or monitoring program.">
          <form className="stack-form" onSubmit={handleCreate}>
            <Input label="Project name" value={form.name} onChange={(event) => setForm((current) => ({ ...current, name: event.target.value }))} />
            <Textarea label="Description" rows={5} value={form.description} onChange={(event) => setForm((current) => ({ ...current, description: event.target.value }))} />
            <Select label="Status" value={form.status} onChange={(event) => setForm((current) => ({ ...current, status: event.target.value }))}>
              <option value="draft">Draft</option>
              <option value="active">Active</option>
              <option value="monitoring">Monitoring</option>
              <option value="archived">Archived</option>
            </Select>
            <div className="split-fields">
              <Input label="Latitude" value={form.latitude} onChange={(event) => setForm((current) => ({ ...current, latitude: event.target.value }))} />
              <Input label="Longitude" value={form.longitude} onChange={(event) => setForm((current) => ({ ...current, longitude: event.target.value }))} />
            </div>
            <Button type="submit">Create project</Button>
          </form>
        </Panel>

        <Panel title="Update project" description="Adjust the project anchor point, status, and descriptive context.">
          <form className="stack-form" onSubmit={handleUpdate}>
            <Select label="Project" value={selectedProjectId} onChange={(event) => setSelectedProjectId(event.target.value)}>
              <option value="">Select a project</option>
              {projects.map((project) => (
                <option key={project.id} value={project.id}>
                  {project.name}
                </option>
              ))}
            </Select>
            <Input label="Project name" value={form.name} onChange={(event) => setForm((current) => ({ ...current, name: event.target.value }))} />
            <Textarea label="Description" rows={5} value={form.description} onChange={(event) => setForm((current) => ({ ...current, description: event.target.value }))} />
            <Select label="Status" value={form.status} onChange={(event) => setForm((current) => ({ ...current, status: event.target.value }))}>
              <option value="draft">Draft</option>
              <option value="active">Active</option>
              <option value="monitoring">Monitoring</option>
              <option value="archived">Archived</option>
            </Select>
            <Button type="submit" variant="secondary" disabled={!selectedProjectId}>
              Update project
            </Button>
          </form>
        </Panel>
      </div>

      <Panel title="Project portfolio" description="A quick operational view of the projects in the platform.">
        {projects.length ? (
          <div className="portfolio-grid">
            {projects.map((project) => (
              <article key={project.id} className="portfolio-card">
                <div className="portfolio-card__header">
                  <h3>{project.name}</h3>
                  <Tag tone="accent">{project.status}</Tag>
                </div>
                <p>{project.description || "No description provided yet."}</p>
                <div className="portfolio-card__meta">
                  <span>Risk: {project.risk_level || "n/a"}</span>
                  <span>Suitability: {project.latest_suitability?.toFixed?.(2) ?? "n/a"}</span>
                </div>
              </article>
            ))}
          </div>
        ) : (
          <EmptyState title="No projects yet" description="Create the first project to organize maps, layers, and AI runs." />
        )}
      </Panel>
    </PageShell>
  );
}
