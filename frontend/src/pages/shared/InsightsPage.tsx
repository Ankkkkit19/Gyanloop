import React, { useEffect, useState } from "react";
import { AlertTriangle, Briefcase, LineChart } from "lucide-react";
import { apiFetch } from "../../lib/api";
import { useAuth } from "../../lib/auth";

interface SyllabusItem {
  id: string;
  subject_code: string;
  unit_number: number;
  title: string;
  planned_hours: number;
  completed_hours: number;
  status: string;
}

interface AtRiskStudent {
  student_id: string;
  full_name: string;
  attendance_pct: number;
  reasons: string[];
}

interface ProjectItem {
  id: string;
  student_name: string;
  entry_type: string;
  title: string;
  organization: string | null;
  start_date: string;
  status: string;
}

interface FeedbackForm {
  id: string;
  title: string;
  questions: { key: string; label: string }[];
}

export function InsightsPage() {
  const { user } = useAuth();
  const [syllabus, setSyllabus] = useState<SyllabusItem[]>([]);
  const [atRisk, setAtRisk] = useState<AtRiskStudent[]>([]);
  const [projects, setProjects] = useState<ProjectItem[]>([]);
  const [forms, setForms] = useState<FeedbackForm[]>([]);
  const [projTitle, setProjTitle] = useState("");
  const [projOrg, setProjOrg] = useState("");
  const [msg, setMsg] = useState("");

  const load = () => {
    apiFetch<SyllabusItem[]>("/syllabus/units").then(setSyllabus).catch(() => setSyllabus([]));
    apiFetch<ProjectItem[]>("/projects").then(setProjects).catch(() => setProjects([]));
    apiFetch<FeedbackForm[]>("/feedback/forms").then(setForms).catch(() => setForms([]));
    if (user?.role === "admin" || user?.role === "teacher") {
      apiFetch<{ students: AtRiskStudent[] }>("/analytics/at-risk")
        .then((res) => setAtRisk(res.students))
        .catch(() => setAtRisk([]));
    }
  };

  useEffect(() => {
    load();
  }, [user?.role]);

  const addProject = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiFetch("/projects", {
      method: "POST",
      body: JSON.stringify({
        entry_type: "project",
        title: projTitle,
        organization: projOrg || null,
        start_date: new Date().toISOString().slice(0, 10),
      }),
    });
    setProjTitle("");
    setProjOrg("");
    setMsg("Project added.");
    load();
  };

  return (
    <div className="space-y-8">
      <div>
        <h1 className="font-heading text-2xl md:text-3xl font-bold">Syllabus, Analytics, Feedback &amp; Projects</h1>
        <p className="text-sm text-muted mt-1">Track unit completion, at-risk alerts, anonymous feedback, and internships.</p>
      </div>

      {msg && <div className="p-3 rounded-xl bg-accent/30 border border-accent text-sm">{msg}</div>}

      {/* At-Risk Analytics (Admin / Teacher) */}
      {(user?.role === "admin" || user?.role === "teacher") && (
        <div className="rounded-card border border-hairline bg-surface p-6 space-y-4">
          <h2 className="font-heading font-bold text-lg flex items-center gap-2">
            <LineChart className="h-4 w-4 text-primary" /> At-Risk Students (&lt;75% Attendance or Low Marks)
          </h2>
          {atRisk.length === 0 ? (
            <p className="text-sm text-muted">All evaluated students are currently on track.</p>
          ) : (
            <div className="space-y-2.5">
              {atRisk.map((st) => (
                <div key={st.student_id} className="p-3.5 rounded-xl bg-red-500/10 border border-red-500/20 flex items-center justify-between text-sm">
                  <span className="font-semibold flex items-center gap-2">
                    <AlertTriangle className="h-4 w-4 text-red-500" /> {st.full_name}
                  </span>
                  <span className="text-xs font-medium">{st.reasons.join(" • ")}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Syllabus Progress */}
      <div className="rounded-card border border-hairline bg-surface p-6 space-y-4">
        <h2 className="font-heading font-bold text-lg">Syllabus Progress</h2>
        <div className="space-y-3">
          {syllabus.map((u) => {
            const pct = u.planned_hours > 0 ? Math.min(100, Math.round((u.completed_hours / u.planned_hours) * 100)) : 0;
            return (
              <div key={u.id} className="p-4 rounded-xl bg-subtle space-y-2">
                <div className="flex items-center justify-between text-sm">
                  <span className="font-semibold">
                    {u.subject_code} • Unit {u.unit_number}: {u.title}
                  </span>
                  <span className="text-xs text-muted">
                    {u.completed_hours} / {u.planned_hours} hrs ({pct}%)
                  </span>
                </div>
                <div className="h-2 rounded-full bg-surface overflow-hidden">
                  <div className="h-full bg-primary rounded-full" style={{ width: `${pct}%` }} />
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Projects & Internships + Anonymous Feedback */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="rounded-card border border-hairline bg-surface p-6 space-y-4">
          <h2 className="font-heading font-bold text-lg flex items-center gap-2">
            <Briefcase className="h-4 w-4 text-primary" /> Projects &amp; Internships
          </h2>
          {user?.role === "student" && (
            <form onSubmit={addProject} className="flex flex-wrap gap-2 pb-3 border-b border-hairline">
              <input
                required
                placeholder="Project or internship title"
                value={projTitle}
                onChange={(e) => setProjTitle(e.target.value)}
                className="flex-1 px-3 py-2 rounded-xl border border-hairline bg-canvas text-sm"
              />
              <input
                placeholder="Organization"
                value={projOrg}
                onChange={(e) => setProjOrg(e.target.value)}
                className="px-3 py-2 rounded-xl border border-hairline bg-canvas text-sm"
              />
              <button type="submit" className="px-4 py-2 rounded-full bg-primary text-primary-fg text-xs font-semibold">
                Add
              </button>
            </form>
          )}
          <div className="space-y-2.5">
            {projects.map((p) => (
              <div key={p.id} className="p-3.5 rounded-xl bg-subtle flex items-center justify-between text-sm">
                <div>
                  <p className="font-semibold">{p.title}</p>
                  <p className="text-xs text-muted">
                    {p.student_name} • {p.organization || "Campus Project"}
                  </p>
                </div>
                <span className="px-2.5 py-0.5 rounded-full bg-accent text-accent-fg text-xs font-semibold capitalize">
                  {p.status}
                </span>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-card border border-hairline bg-surface p-6 space-y-4">
          <h2 className="font-heading font-bold text-lg">Anonymous Feedback Forms</h2>
          {forms.map((fm) => (
            <div key={fm.id} className="p-4 rounded-xl bg-subtle space-y-2">
              <p className="font-semibold text-sm">{fm.title}</p>
              <ul className="text-xs text-muted list-disc pl-4 space-y-1">
                {fm.questions.map((q) => (
                  <li key={q.key}>{q.label}</li>
                ))}
              </ul>
              <p className="text-[11px] text-muted pt-1">
                Privacy protected: one-way submission hash prevents duplicates without storing student identity.
              </p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
