import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, BookOpen } from "lucide-react";
import { apiFetch } from "../../lib/api";
import { useAuth } from "../../lib/auth";

interface DashboardCard {
  label: string;
  value: string | number;
}

interface SubjectRow {
  subject_id: string;
  code: string;
  name: string;
  credits: number;
  attendance_threshold_pct: number;
  section_name: string;
  student_name?: string;
}

export function DashboardPage() {
  const { user } = useAuth();
  const [cards, setCards] = useState<DashboardCard[]>([]);
  const [subjects, setSubjects] = useState<SubjectRow[]>([]);

  useEffect(() => {
    apiFetch<{ cards: DashboardCard[] }>("/dashboard/summary")
      .then((res) => setCards(res.cards))
      .catch(() => setCards([]));

    apiFetch<SubjectRow[]>("/academics/my-subjects")
      .then((res) => setSubjects(res))
      .catch(() => setSubjects([]));
  }, []);

  return (
    <div className="space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <span className="inline-block px-3 py-1 rounded-full bg-accent text-accent-fg text-xs font-semibold capitalize mb-2">
            {user?.role} Dashboard
          </span>
          <h1 className="font-heading text-2xl md:text-3xl font-bold">
            Hello, {user?.full_name}
          </h1>
          <p className="text-sm text-muted mt-1">Here is your live academic overview.</p>
        </div>

        <Link
          to="/academics"
          className="self-start px-5 py-2.5 rounded-full bg-primary text-primary-fg text-sm font-semibold inline-flex items-center gap-2"
        >
          {user?.role === "admin" ? "Manage Academics" : "View Subjects"}
          <ArrowRight className="h-4 w-4" />
        </Link>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {cards.map((card) => (
          <div key={card.label} className="rounded-card border border-hairline bg-surface p-5">
            <p className="text-xs font-medium text-muted">{card.label}</p>
            <p className="font-heading text-3xl font-bold mt-2">{card.value}</p>
          </div>
        ))}
      </div>

      {/* Scoped Subjects Table */}
      <div className="rounded-card border border-hairline bg-surface overflow-hidden">
        <div className="px-5 py-4 border-b border-hairline flex items-center justify-between">
          <div className="flex items-center gap-2">
            <BookOpen className="h-4 w-4 text-primary" />
            <h2 className="font-heading font-bold text-base">
              {user?.role === "admin" ? "All Active Subjects" : "My Subjects"}
            </h2>
          </div>
          <span className="text-xs text-muted">{subjects.length} total</span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-subtle text-xs uppercase text-muted">
              <tr>
                <th className="px-5 py-3 font-semibold">Code</th>
                <th className="px-5 py-3 font-semibold">Subject</th>
                <th className="px-5 py-3 font-semibold">Section</th>
                <th className="px-5 py-3 font-semibold">Credits</th>
                <th className="px-5 py-3 font-semibold">Min Attendance</th>
                {user?.role === "parent" && <th className="px-5 py-3 font-semibold">Student</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-hairline">
              {subjects.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-5 py-6 text-center text-muted">
                    No subjects found for your account yet.
                  </td>
                </tr>
              ) : (
                subjects.map((s, idx) => (
                  <tr key={`${s.subject_id}-${idx}`} className="hover:bg-subtle/60">
                    <td className="px-5 py-3.5 font-mono text-xs font-semibold">{s.code}</td>
                    <td className="px-5 py-3.5 font-medium">{s.name}</td>
                    <td className="px-5 py-3.5">{s.section_name}</td>
                    <td className="px-5 py-3.5">{s.credits}</td>
                    <td className="px-5 py-3.5">{s.attendance_threshold_pct}%</td>
                    {user?.role === "parent" && <td className="px-5 py-3.5">{s.student_name}</td>}
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
