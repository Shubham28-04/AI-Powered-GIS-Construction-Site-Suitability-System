import { motion } from "framer-motion";
import { ArrowRight, Bot, Map, ShieldCheck, Sparkles } from "lucide-react";
import { Link } from "react-router-dom";

import { MetricCard, Panel, Tag } from "../components/ui";

const heroMetrics = [
  { label: "AI Modules", value: "5", note: "CNN, AGIRE, placement, uncertainty, analytics" },
  { label: "GIS Modes", value: "12+", note: "Clustering, routing, geofencing, heatmaps, polygon analysis" },
  { label: "Product Focus", value: "SaaS", note: "Auth, projects, admin, deployment, modern UX" },
];

const features = [
  {
    icon: Map,
    title: "Advanced GIS workspace",
    description:
      "Interactive mapping, basemap switching, routing, clustering, GeoJSON layers, polygon analysis, and geofence-aware exploration.",
  },
  {
    icon: ShieldCheck,
    title: "Secure project platform",
    description:
      "JWT auth, role-based access, user profiles, protected routes, admin oversight, and project-scoped geospatial data management.",
  },
  {
    icon: Bot,
    title: "Low-resource AI intelligence",
    description:
      "A lightweight pipeline classifies soil, fuses GIS features, predicts risk, ranks construction sites, and reports recommendation confidence.",
  },
];

export function HomePage() {
  return (
    <div className="marketing-shell">
      <header className="marketing-nav">
        <div className="marketing-nav__brand">
          <div className="sidebar__logo">GB</div>
          <div>
            <p className="sidebar__eyebrow">GeoBuild AI</p>
            <h1 className="sidebar__title">Modern GIS AI Platform</h1>
          </div>
        </div>
        <div className="marketing-nav__links">
          <Link to="/about">About</Link>
          <Link to="/contact">Contact</Link>
          <Link to="/login">Login</Link>
          <Link to="/signup" className="button button--primary">
            Get started
          </Link>
        </div>
      </header>

      <main className="marketing-main">
        <section className="hero-grid">
          <motion.div initial={{ opacity: 0, y: 24 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.35 }}>
            <Tag tone="success">Production-grade GIS AI SaaS</Tag>
            <h2 className="hero-title">
              Build safer sites with geospatial intelligence, live maps, and explainable AI construction scoring.
            </h2>
            <p className="hero-copy">
              GeoBuild AI turns your original research idea into a full product platform: secure user accounts,
              premium maps, route and polygon analytics, AI location recommendations, risk prediction, and an admin-ready
              data backbone.
            </p>
            <div className="hero-actions">
              <Link to="/signup" className="button button--primary">
                Launch Workspace
                <ArrowRight size={16} />
              </Link>
              <Link to="/login" className="button button--secondary">
                Sign in
              </Link>
            </div>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, scale: 0.97 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.4, delay: 0.08 }}
            className="hero-preview"
          >
            <div className="hero-preview__top">
              <Tag tone="accent">Adaptive Geo-Intelligent Risk Engine</Tag>
              <Tag tone="warning">Live GIS Controls</Tag>
            </div>
            <div className="hero-preview__map">
              <div className="hero-preview__mesh" />
              <div className="hero-preview__pin hero-preview__pin--one" />
              <div className="hero-preview__pin hero-preview__pin--two" />
              <div className="hero-preview__panel">
                <p className="eyebrow">AI Snapshot</p>
                <h3>Suitability 85.2</h3>
                <p>Low risk | High confidence | Recommended Grid-A3</p>
              </div>
            </div>
          </motion.div>
        </section>

        <section className="metric-grid">
          {heroMetrics.map((metric) => (
            <MetricCard key={metric.label} {...metric} tone="primary" />
          ))}
        </section>

        <section className="feature-grid">
          {features.map((feature) => {
            const Icon = feature.icon;
            return (
              <Panel key={feature.title} title={feature.title} description={feature.description}>
                <div className="feature-card__icon">
                  <Icon size={20} />
                </div>
              </Panel>
            );
          })}
        </section>

        <section className="cta-banner">
          <div>
            <p className="eyebrow">Portfolio-worthy execution</p>
            <h3 className="cta-banner__title">From GIS prototype to premium SaaS platform.</h3>
          </div>
          <Link to="/signup" className="button button--primary">
            Create account
            <Sparkles size={16} />
          </Link>
        </section>
      </main>
    </div>
  );
}
