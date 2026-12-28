import React, { useState } from "react";
import { apiFetch } from "../../lib/api";
import { useAuth } from "../../lib/auth";

export function ProfilePage() {
  const { user, refreshUser } = useAuth();
  const [fullName, setFullName] = useState(user?.full_name || "");
  const [phone, setPhone] = useState(user?.phone || "");
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");

  const handleProfileSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setNotice("");
    setError("");
    try {
      await apiFetch("/users/me", {
        method: "PATCH",
        body: JSON.stringify({ full_name: fullName, phone }),
      });
      await refreshUser();
      setNotice("Profile updated.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update profile");
    }
  };

  const handlePasswordChange = async (e: React.FormEvent) => {
    e.preventDefault();
    setNotice("");
    setError("");
    try {
      await apiFetch("/users/me/change-password", {
        method: "POST",
        body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
      });
      setCurrentPassword("");
      setNewPassword("");
      setNotice("Password changed successfully.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to change password");
    }
  };

  return (
    <div className="max-w-2xl space-y-6">
      <div>
        <h1 className="font-heading text-2xl md:text-3xl font-bold">My Profile</h1>
        <p className="text-sm text-muted mt-1">Manage your personal details and account security.</p>
      </div>

      {notice && <div className="p-3 rounded-xl bg-accent/30 border border-accent text-sm">{notice}</div>}
      {error && (
        <div className="p-3 rounded-xl bg-red-500/10 border border-red-500/30 text-sm text-red-600 dark:text-red-400">
          {error}
        </div>
      )}

      <form onSubmit={handleProfileSave} className="rounded-card border border-hairline bg-surface p-6 space-y-4">
        <h2 className="font-heading font-bold text-lg">Personal Information</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold mb-1.5">Full Name</label>
            <input
              type="text"
              required
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl border border-hairline bg-canvas text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1.5">Phone</label>
            <input
              type="text"
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl border border-hairline bg-canvas text-sm"
            />
          </div>
        </div>
        <div className="text-xs text-muted">
          Email: <span className="font-medium text-ink">{user?.email}</span> • Role:{" "}
          <span className="capitalize font-medium text-ink">{user?.role}</span>
        </div>
        <button
          type="submit"
          className="px-5 py-2.5 rounded-full bg-primary text-primary-fg text-sm font-semibold"
        >
          Save changes
        </button>
      </form>

      <form onSubmit={handlePasswordChange} className="rounded-card border border-hairline bg-surface p-6 space-y-4">
        <h2 className="font-heading font-bold text-lg">Change Password</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold mb-1.5">Current Password</label>
            <input
              type="password"
              required
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl border border-hairline bg-canvas text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1.5">New Password (min 8 chars)</label>
            <input
              type="password"
              required
              minLength={8}
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl border border-hairline bg-canvas text-sm"
            />
          </div>
        </div>
        <button
          type="submit"
          className="px-5 py-2.5 rounded-full border border-hairline bg-subtle text-sm font-semibold hover:border-primary"
        >
          Update password
        </button>
      </form>
    </div>
  );
}
