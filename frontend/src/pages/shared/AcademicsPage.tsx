import React, { useEffect, useState } from "react";
import { Upload } from "lucide-react";
import { apiFetch } from "../../lib/api";
import { useAuth } from "../../lib/auth";

interface Dept {
  id: string;
  code: string;
  name: string;
}

interface SubjectItem {
  subject_id: string;
  code: string;
  name: string;
  credits: number;
  section_id: string | null;
  section_name: string;
}

interface RosterStudent {
  student_id: string;
  full_name: string;
  email: string;
  roll_number: string | null;
}

export function AcademicsPage() {
  const { user } = useAuth();
  const [departments, setDepartments] = useState<Dept[]>([]);
  const [deptCode, setDeptCode] = useState("");
  const [deptName, setDeptName] = useState("");
  const [subjects, setSubjects] = useState<SubjectItem[]>([]);
  const [roster, setRoster] = useState<RosterStudent[]>([]);
  const [selectedTitle, setSelectedTitle] = useState("");
  const [csvResult, setCsvResult] = useState("");
  const [error, setError] = useState("");

  const loadData = () => {
    apiFetch<SubjectItem[]>("/academics/my-subjects")
      .then(setSubjects)
      .catch(() => setSubjects([]));
    if (user?.role === "admin") {
      apiFetch<Dept[]>("/admin/departments")
        .then(setDepartments)
        .catch(() => setDepartments([]));
    }
  };

  useEffect(() => {
    loadData();
  }, [user?.role]);

  const handleCreateDept = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      await apiFetch("/admin/departments", {
        method: "POST",
        body: JSON.stringify({ code: deptCode, name: deptName }),
      });
      setDeptCode("");
      setDeptName("");
      loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create department");
    }
  };

  const handleEnrollmentCsv = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError("");
    setCsvResult("");
    const form = new FormData();
    form.append("file", file);
    try {
      const res = await apiFetch<{ created: number; skipped: number; errors: string[] }>(
        "/admin/enrollments/import-csv",
        { method: "POST", body: form }
      );
      setCsvResult(`Imported: ${res.created}, Skipped: ${res.skipped}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "CSV import failed");
    }
  };

  const viewRoster = async (s: SubjectItem) => {
    if (!s.section_id) return;
    setSelectedTitle(`${s.code} — Section ${s.section_name}`);
    const data = await apiFetch<RosterStudent[]>(
      `/academics/roster?subject_id=${s.subject_id}&section_id=${s.section_id}`
    );
    setRoster(data);
  };

  return (
    <div className="space-y-8">
      <div>
        <h1 className="font-heading text-2xl md:text-3xl font-bold">
          {user?.role === "admin" ? "Academics & Enrollment" : "My Classes & Subjects"}
        </h1>
        <p className="text-sm text-muted mt-1">
          {user?.role === "admin"
            ? "Manage departments, subjects, and bulk CSV enrollments."
            : "View your assigned or enrolled subjects and class rosters."}
        </p>
      </div>

      {error && (
        <div className="p-3 rounded-xl bg-red-500/10 border border-red-500/30 text-sm text-red-600 dark:text-red-400">
          {error}
        </div>
      )}
      {csvResult && <div className="p-3 rounded-xl bg-accent/30 border border-accent text-sm">{csvResult}</div>}

      {user?.role === "admin" && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <form onSubmit={handleCreateDept} className="rounded-card border border-hairline bg-surface p-6 space-y-4">
            <h2 className="font-heading font-bold text-lg">Add Department</h2>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <input
                required
                placeholder="Code (e.g. ME)"
                value={deptCode}
                onChange={(e) => setDeptCode(e.target.value)}
                className="px-3.5 py-2.5 rounded-xl border border-hairline bg-canvas text-sm"
              />
              <input
                required
                placeholder="Department Name"
                value={deptName}
                onChange={(e) => setDeptName(e.target.value)}
                className="sm:col-span-2 px-3.5 py-2.5 rounded-xl border border-hairline bg-canvas text-sm"
              />
            </div>
            <button type="submit" className="px-5 py-2 rounded-full bg-primary text-primary-fg text-sm font-semibold">
              Create Department
            </button>
            <div className="pt-2 flex flex-wrap gap-2">
              {departments.map((d) => (
                <span key={d.id} className="px-3 py-1 rounded-full bg-subtle text-xs font-medium">
                  {d.code} — {d.name}
                </span>
              ))}
            </div>
          </form>

          <div className="rounded-card border border-hairline bg-surface p-6 space-y-4">
            <h2 className="font-heading font-bold text-lg">Bulk Enrollment CSV Import</h2>
            <p className="text-xs text-muted">
              Columns: <code>student_email,subject_code,section_name,academic_year</code>
            </p>
            <label className="inline-flex items-center gap-2 px-5 py-2.5 rounded-full border border-hairline bg-subtle text-sm font-semibold cursor-pointer hover:border-primary">
              <Upload className="h-4 w-4" />
              Upload Enrollments CSV
              <input type="file" accept=".csv" onChange={handleEnrollmentCsv} className="hidden" />
            </label>
          </div>
        </div>
      )}

      <div className="rounded-card border border-hairline bg-surface overflow-hidden">
        <div className="px-5 py-4 border-b border-hairline font-heading font-bold">Subjects</div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-subtle text-xs uppercase text-muted">
              <tr>
                <th className="px-5 py-3">Code</th>
                <th className="px-5 py-3">Name</th>
                <th className="px-5 py-3">Section</th>
                <th className="px-5 py-3">Credits</th>
                {user?.role === "teacher" && <th className="px-5 py-3">Roster</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-hairline">
              {subjects.map((s, idx) => (
                <tr key={`${s.subject_id}-${idx}`}>
                  <td className="px-5 py-3.5 font-mono text-xs font-semibold">{s.code}</td>
                  <td className="px-5 py-3.5 font-medium">{s.name}</td>
                  <td className="px-5 py-3.5">{s.section_name}</td>
                  <td className="px-5 py-3.5">{s.credits}</td>
                  {user?.role === "teacher" && (
                    <td className="px-5 py-3.5">
                      <button
                        type="button"
                        onClick={() => viewRoster(s)}
                        className="px-3.5 py-1 rounded-full bg-subtle border border-hairline text-xs font-semibold hover:border-primary"
                      >
                        View Roster
                      </button>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {selectedTitle && (
        <div className="rounded-card border border-hairline bg-surface p-5 space-y-3">
          <h3 className="font-heading font-bold">Roster: {selectedTitle}</h3>
          {roster.length === 0 ? (
            <p className="text-sm text-muted">No active students enrolled.</p>
          ) : (
            <ul className="divide-y divide-hairline text-sm">
              {roster.map((r) => (
                <li key={r.student_id} className="py-2 flex items-center justify-between">
                  <span className="font-medium">{r.full_name}</span>
                  <span className="text-xs text-muted">{r.roll_number || r.email}</span>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}
