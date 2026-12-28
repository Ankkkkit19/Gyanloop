import React, { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { ArrowLeft, GraduationCap } from "lucide-react";
import { apiFetch } from "../../lib/api";

export function ResetPasswordPage() {
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token");

  const [email, setEmail] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleForgot = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    setMessage("");
    try {
      const res = await apiFetch<{ message: string }>("/auth/forgot-password", {
        method: "POST",
        body: JSON.stringify({ email }),
      });
      setMessage(res.message);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Request failed");
    } finally {
      setLoading(false);
    }
  };

  const handleReset = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    setMessage("");
    try {
      const res = await apiFetch<{ message: string }>("/auth/reset-password", {
        method: "POST",
        body: JSON.stringify({ token, new_password: newPassword }),
      });
      setMessage(res.message);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Reset failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-canvas text-ink flex items-center justify-center p-4">
      <div className="w-full max-w-md bg-surface border border-hairline rounded-card p-7 space-y-5">
        <Link to="/login" className="inline-flex items-center gap-1.5 text-xs text-muted hover:text-ink">
          <ArrowLeft className="h-3.5 w-3.5" /> Back to login
        </Link>

        <div className="flex items-center gap-2">
          <span className="h-8 w-8 rounded-full bg-primary text-primary-fg flex items-center justify-center">
            <GraduationCap className="h-4 w-4" />
          </span>
          <h1 className="font-heading text-xl font-bold">
            {token ? "Set a new password" : "Reset your password"}
          </h1>
        </div>

        {message && (
          <div className="p-3 rounded-xl bg-accent/30 border border-accent text-sm">{message}</div>
        )}
        {error && (
          <div className="p-3 rounded-xl bg-red-500/10 border border-red-500/30 text-sm text-red-600 dark:text-red-400">
            {error}
          </div>
        )}

        {!token ? (
          <form onSubmit={handleForgot} className="space-y-4">
            <p className="text-sm text-muted">
              Enter your registered college email and we will send a one-time reset link.
            </p>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@gyanloop.edu"
              className="w-full px-3.5 py-2.5 rounded-xl border border-hairline bg-canvas text-sm outline-none focus:border-primary"
            />
            <button
              type="submit"
              disabled={loading}
              className="w-full py-2.5 rounded-full bg-primary text-primary-fg text-sm font-semibold"
            >
              {loading ? "Sending..." : "Send reset link"}
            </button>
          </form>
        ) : (
          <form onSubmit={handleReset} className="space-y-4">
            <p className="text-sm text-muted">Choose a strong password (at least 8 characters).</p>
            <input
              type="password"
              required
              minLength={8}
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              placeholder="New password"
              className="w-full px-3.5 py-2.5 rounded-xl border border-hairline bg-canvas text-sm outline-none focus:border-primary"
            />
            <button
              type="submit"
              disabled={loading}
              className="w-full py-2.5 rounded-full bg-primary text-primary-fg text-sm font-semibold"
            >
              {loading ? "Updating..." : "Update password"}
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
