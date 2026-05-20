import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { AuthLayout } from "../components/AuthLayout";
import { Button, Input } from "../components/ui";
import { useAuth } from "../contexts/AuthContext";
import { useToast } from "../contexts/ToastContext";

export function LoginPage() {
  const navigate = useNavigate();
  const { login } = useAuth();
  const { pushToast } = useToast();
  const [form, setForm] = useState({ email: "admin@geobuild.ai", password: "Admin@12345" });
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setSubmitting(true);
    try {
      await login(form);
      pushToast({ title: "Welcome back", message: "Your GIS workspace is ready.", tone: "success" });
      navigate("/dashboard");
    } catch (error) {
      pushToast({ title: "Login failed", message: error.message, tone: "warning" });
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AuthLayout
      eyebrow="Secure Login"
      title="Open your GIS workspace and continue the site review"
      description="Sign in to access projects, saved points, map tools, and analysis history."
      panelTitle="Sign in"
      panelDescription="Use your account to continue working with the platform."
    >
      <form className="stack-form" onSubmit={handleSubmit}>
        <Input
          label="Email"
          type="email"
          value={form.email}
          onChange={(event) => setForm((current) => ({ ...current, email: event.target.value }))}
        />
        <Input
          label="Password"
          type="password"
          value={form.password}
          onChange={(event) => setForm((current) => ({ ...current, password: event.target.value }))}
        />
        <Button type="submit" disabled={submitting}>
          {submitting ? "Signing in..." : "Sign in"}
        </Button>
        <p className="auth-links">
          <Link to="/forgot-password">Forgot password?</Link>
          <Link to="/signup">Create account</Link>
        </p>
      </form>
    </AuthLayout>
  );
}
