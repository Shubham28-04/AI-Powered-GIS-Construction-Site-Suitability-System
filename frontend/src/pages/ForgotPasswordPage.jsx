import { useState } from "react";
import { Link } from "react-router-dom";

import { AuthLayout } from "../components/AuthLayout";
import { Button, Input } from "../components/ui";
import { useAuth } from "../contexts/AuthContext";
import { useToast } from "../contexts/ToastContext";

export function ForgotPasswordPage() {
  const { forgotPassword, resetPassword } = useAuth();
  const { pushToast } = useToast();
  const [email, setEmail] = useState("");
  const [token, setToken] = useState("");
  const [newPassword, setNewPassword] = useState("");

  async function handleRequest(event) {
    event.preventDefault();
    try {
      const response = await forgotPassword({ email });
      if (response.reset_token) {
        setToken(response.reset_token);
      }
      pushToast({ title: "Reset flow prepared", message: response.message, tone: "success" });
    } catch (error) {
      pushToast({ title: "Unable to continue", message: error.message, tone: "warning" });
    }
  }

  async function handleReset(event) {
    event.preventDefault();
    try {
      const response = await resetPassword({ token, new_password: newPassword });
      pushToast({ title: "Password updated", message: response.message, tone: "success" });
      setToken("");
      setNewPassword("");
    } catch (error) {
      pushToast({ title: "Reset failed", message: error.message, tone: "warning" });
    }
  }

  return (
    <AuthLayout
      eyebrow="Account Recovery"
      title="Recover your workspace access without leaving the app"
      description="Generate a reset token for local development, then set a new password to return to the dashboard."
      panelTitle="Reset password"
      panelDescription="Request a token first, then apply the new password below."
    >
      <form className="stack-form" onSubmit={handleRequest}>
        <Input label="Email" type="email" value={email} onChange={(event) => setEmail(event.target.value)} />
        <Button type="submit">Generate reset token</Button>
      </form>

      <form className="stack-form" onSubmit={handleReset}>
        <Input label="Reset token" value={token} onChange={(event) => setToken(event.target.value)} />
        <Input
          label="New password"
          type="password"
          value={newPassword}
          onChange={(event) => setNewPassword(event.target.value)}
        />
        <Button type="submit" variant="secondary">
          Reset password
        </Button>
      </form>

      <p className="auth-links">
        <Link to="/login">Back to login</Link>
      </p>
    </AuthLayout>
  );
}
