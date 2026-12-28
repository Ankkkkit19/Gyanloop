import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { GraduationCap, Lock, Mail } from "lucide-react";
import { useAuth } from "../../lib/auth";

const DEMO_ACCOUNTS = [
  { label: "Admin", email: "admin@gyanloop.edu", pass: "Admin@123" },
  { label: "Teacher", email: "prof.sharma@gyanloop.edu", pass: "Teacher@123" },
  { label: "Student", email: "ananya.verma@gyanloop.edu", pass: "Student@123" },
  { label: "Parent", email: "rajesh.verma@gyanloop.edu", pass: "Parent@123" },
];

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await login(email, password);
      navigate("/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-canvas text-ink flex items-center justify-center p-4">
      <div className="w-full max-w-md bg-surface border border-hairline rounded-card p-7 space-y-6">
        <div className="flex items-center justify-between">
          <Link to="/" className="flex items-center gap-2">
            <span className="h-9 w-9 rounded-full bg-primary text-primary-fg flex items-center justify-center">
              <GraduationCap className="h-5 w-5" />
            </span>
            <span className="font-heading font-bold text-xl">Gyanloop</span>
          </Link>
          <span className="text-xs px-3 py-1 rounded-full bg-accent text-accent-fg font-semibold">
            Portal Login
          </span>
        </div>

        <div>
          <h1 className="font-heading text-2xl font-bold">Welcome back</h1>
          <p className="text-sm text-muted mt-1">Sign in with your college credentials.</p>
        </div>

        {error && (
          <div role="alert" className="p-3 rounded-xl bg-red-500/10 border border-red-500/30 text-sm text-red-600 dark:text-red-400">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label htmlFor="email" className="block text-xs font-semibold mb-1.5">
              College Email
            </label>
            <div className="flex items-center gap-2 px-3.5 py-2.5 rounded-xl border border-hairline bg-canvas focus-within:border-primary">
              <Mail className="h-4 w-4 text-muted" />
              <input
                id="email"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@gyanloop.edu"
                className="flex-1 bg-transparent text-sm outline-none"
              />
            </div>
          </div>

          <div>
            <div className="flex items-center justify-between mb-1.5">
              <label htmlFor="password" className="block text-xs font-semibold">
                Password
              </label>
              <Link to="/forgot-password" className="text-xs text-primary hover:underline">
                Forgot password?
              </Link>
            </div>
            <div className="flex items-center gap-2 px-3.5 py-2.5 rounded-xl border border-hairline bg-canvas focus-within:border-primary">
              <Lock className="h-4 w-4 text-muted" />
              <input
                id="password"
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="flex-1 bg-transparent text-sm outline-none"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full py-3 rounded-full bg-primary text-primary-fg text-sm font-semibold hover:opacity-95 transition-opacity disabled:opacity-60"
          >
            {submitting ? "Signing in..." : "Sign in"}
          </button>
        </form>

        <div className="pt-4 border-t border-hairline">
          <p className="text-xs text-muted mb-2.5">Quick-fill seeded demo accounts:</p>
          <div className="grid grid-cols-2 gap-2">
            {DEMO_ACCOUNTS.map((acc) => (
              <button
                key={acc.label}
                type="button"
                onClick={() => {
                  setEmail(acc.email);
                  setPassword(acc.pass);
                }}
                className="px-3 py-1.5 rounded-full border border-hairline bg-subtle text-xs font-medium hover:border-primary transition-colors"
              >
                {acc.label}
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
