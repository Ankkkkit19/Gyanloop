import React, { useEffect, useState } from "react";
import { Upload } from "lucide-react";
import { apiFetch } from "../../lib/api";

interface UserRow {
  id: string;
  email: string;
  full_name: string;
  role: string;
  is_active: boolean;
}

export function UsersPage() {
  const [users, setUsers] = useState<UserRow[]>([]);
  const [roleFilter, setRoleFilter] = useState("");
  const [search, setSearch] = useState("");
  const [statusMsg, setStatusMsg] = useState("");

  const loadUsers = () => {
    const params = new URLSearchParams();
    if (roleFilter) params.set("role", roleFilter);
    if (search) params.set("search", search);
    apiFetch<{ items: UserRow[] }>(`/admin/users?${params.toString()}`)
      .then((res) => setUsers(res.items))
      .catch(() => setUsers([]));
  };

  useEffect(() => {
    loadUsers();
  }, [roleFilter]);

  const handleUsersCsv = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const form = new FormData();
    form.append("file", file);
    const res = await apiFetch<{ created: number; skipped: number }>("/admin/users/import-csv", {
      method: "POST",
      body: form,
    });
    setStatusMsg(`Users imported: ${res.created}, skipped: ${res.skipped}`);
    loadUsers();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="font-heading text-2xl md:text-3xl font-bold">Users &amp; Roles</h1>
          <p className="text-sm text-muted mt-1">Manage admins, teachers, students, and parents.</p>
        </div>

        <label className="self-start inline-flex items-center gap-2 px-5 py-2.5 rounded-full bg-primary text-primary-fg text-sm font-semibold cursor-pointer">
          <Upload className="h-4 w-4" />
          Import Users CSV
          <input type="file" accept=".csv" onChange={handleUsersCsv} className="hidden" />
        </label>
      </div>

      {statusMsg && <div className="p-3 rounded-xl bg-accent/30 border border-accent text-sm">{statusMsg}</div>}

      <div className="flex flex-wrap gap-3">
        <input
          type="search"
          placeholder="Search name or email..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && loadUsers()}
          className="px-4 py-2 rounded-full border border-hairline bg-surface text-sm outline-none focus:border-primary"
        />
        <select
          value={roleFilter}
          onChange={(e) => setRoleFilter(e.target.value)}
          className="px-4 py-2 rounded-full border border-hairline bg-surface text-sm outline-none"
        >
          <option value="">All Roles</option>
          <option value="admin">Admin</option>
          <option value="teacher">Teacher</option>
          <option value="student">Student</option>
          <option value="parent">Parent</option>
        </select>
        <button
          type="button"
          onClick={loadUsers}
          className="px-4 py-2 rounded-full border border-hairline bg-subtle text-sm font-semibold"
        >
          Filter
        </button>
      </div>

      <div className="rounded-card border border-hairline bg-surface overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-subtle text-xs uppercase text-muted">
              <tr>
                <th className="px-5 py-3">Name</th>
                <th className="px-5 py-3">Email</th>
                <th className="px-5 py-3">Role</th>
                <th className="px-5 py-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-hairline">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="px-5 py-3.5 font-medium">{u.full_name}</td>
                  <td className="px-5 py-3.5 text-muted">{u.email}</td>
                  <td className="px-5 py-3.5 capitalize">{u.role}</td>
                  <td className="px-5 py-3.5">
                    <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-accent text-accent-fg">
                      {u.is_active ? "Active" : "Inactive"}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
