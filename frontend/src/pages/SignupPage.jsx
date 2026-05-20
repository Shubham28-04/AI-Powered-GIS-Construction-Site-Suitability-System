import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { AuthLayout } from "../components/AuthLayout";
import { Button, Input } from "../components/ui";
import { useAuth } from "../contexts/AuthContext";
import { useToast } from "../contexts/ToastContext";

export function SignupPage() {
  const navigate = useNavigate();
  const { signup } = useAuth();
  const { pushToast } = useToast();
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    company: "",
    password: "",
  });
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setSubmitting(true);
    try {
      await signup(form);
      pushToast({ title: "Account created", message: "Your workspace is ready to use.", tone: "success" });
      navigate("/dashboard");
    } catch (error) {
      pushToast({ title: "Signup failed", message: error.message, tone: "warning" });
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AuthLayout
      eyebrow="Create Account"
      title="Start a cleaner GIS AI workspace for your site analysis"
      description="Create an account to store site points, route plans, project summaries, and AI-assisted results."
      panelTitle="Create account"
      panelDescription="Set up your login details and open the project workspace."
    >
      <form className="stack-form" onSubmit={handleSubmit}>
        <Input
          label="Full name"
          value={form.full_name}
          onChange={(event) => setForm((current) => ({ ...current, full_name: event.target.value }))}
        />
        <Input
          label="Email"
          type="email"
          value={form.email}
          onChange={(event) => setForm((current) => ({ ...current, email: event.target.value }))}
        />
        <Input
          label="Company"
          value={form.company}
          onChange={(event) => setForm((current) => ({ ...current, company: event.target.value }))}
        />
        <Input
          label="Password"
          type="password"
          value={form.password}
          onChange={(event) => setForm((current) => ({ ...current, password: event.target.value }))}
        />
        <Button type="submit" disabled={submitting}>
          {submitting ? "Creating account..." : "Create account"}
        </Button>
        <p className="auth-links">
          <Link to="/login">Already have an account?</Link>
        </p>
      </form>
    </AuthLayout>
  );
}
