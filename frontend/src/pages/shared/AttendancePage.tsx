import React, { useEffect, useState } from "react";
import { AlertTriangle, Download, History } from "lucide-react";
import { apiFetch, getAccessToken } from "../../lib/api";
import { useAuth } from "../../lib/auth";

interface SubjectOpt {
  subject_id: string;
  code: string;
  name: string;
  section_id: string | null;
  section_name: string;
}

interface RosterStudent {
  student_id: string;
  full_name: string;
  roll_number: string | null;
}

interface SummaryRow {
  student_id: string;
  student_name: string;
  subject_id: string;
  subject_code: string;
  subject_name: string;
  total_sessions: number;
  attended_sessions: number;
  percentage: number;
  threshold_pct: number;
  below_threshold: boolean;
}

interface SessionItem {
  id: string;
  session_date: string;
  slot_label: string;
  topic_covered: string | null;
  records: { record_id: string; student_name: string; status: string }[];
}

export function AttendancePage() {
  const { user } = useAuth();
  const [summary, setSummary] = useState<SummaryRow[]>([]);
  const [subjects, setSubjects] = useState<SubjectOpt[]>([]);
  const [selectedIdx, setSelectedIdx] = useState(0);
  const [roster, setRoster] = useState<RosterStudent[]>([]);
  const [statuses, setStatuses] = useState<Record<string, string>>({});
  const [sessionDate, setSessionDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [slotLabel, setSlotLabel] = useState("Lecture 1");
  const [topic, setTopic] = useState("");
  const [sessions, setSessions] = useState<SessionItem[]>([]);
  const [msg, setMsg] = useState("");

  const loadAll = () => {
    apiFetch<SummaryRow[]>("/attendance/summary").then(setSummary).catch(() => setSummary([]));
    if (user?.role === "teacher" || user?.role === "admin") {
      apiFetch<SubjectOpt[]>("/academics/my-subjects").then(setSubjects).catch(() => setSubjects([]));
      apiFetch<SessionItem[]>("/attendance/sessions").then(setSessions).catch(() => setSessions([]));
    }
  };

  useEffect(() => {
    loadAll();
  }, [user?.role]);

  useEffect(() => {
    const sub = subjects[selectedIdx];
    if (!sub || !sub.section_id || user?.role !== "teacher") return;
    apiFetch<RosterStudent[]>(`/academics/roster?subject_id=${sub.subject_id}&section_id=${sub.section_id}`)
      .then((list) => {
        setRoster(list);
        const init: Record<string, string> = {};
        list.forEach((s) => {
          init[s.student_id] = "present";
        });
        setStatuses(init);
      })
      .catch(() => setRoster([]));
  }, [subjects, selectedIdx, user?.role]);

  const handleSaveSession = async (e: React.FormEvent) => {
    e.preventDefault();
    const sub = subjects[selectedIdx];
    if (!sub || !sub.section_id) return;
    setMsg("");
    await apiFetch("/attendance/sessions", {
      method: "POST",
      body: JSON.stringify({
        subject_id: sub.subject_id,
        section_id: sub.section_id,
        session_date: sessionDate,
        slot_label: slotLabel,
        topic_covered: topic || null,
        records: roster.map((r) => ({
          student_id: r.student_id,
          status: statuses[r.student_id] || "present",
        })),
      }),
    });
    setTopic("");
    setMsg("Attendance session recorded.");
    loadAll();
  };

  const handleEditRecord = async (recordId: string, newStatus: string) => {
    const reason = window.prompt("Enter reason for attendance edit (logged in audit history):");
    if (!reason || reason.trim().length < 3) return;
    await apiFetch(`/attendance/records/${recordId}`, {
      method: "PATCH",
      body: JSON.stringify({ status: newStatus, reason: reason.trim() }),
    });
    setMsg("Attendance updated and logged.");
    loadAll();
  };

  const handleExport = async () => {
    const base = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";
    const res = await fetch(`${base}/attendance/export`, {
      headers: { Authorization: `Bearer ${getAccessToken()}` },
      credentials: "include",
    });
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "gyanloop_attendance.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="font-heading text-2xl md:text-3xl font-bold">Attendance</h1>
          <p className="text-sm text-muted mt-1">Subject-wise percentages, 75% guardrails, and edit history.</p>
        </div>
        <button
          type="button"
          onClick={handleExport}
          className="self-start inline-flex items-center gap-2 px-5 py-2.5 rounded-full border border-hairline bg-surface text-sm font-semibold hover:border-primary"
        >
          <Download className="h-4 w-4" /> Export CSV
        </button>
      </div>

      {msg && <div className="p-3 rounded-xl bg-accent/30 border border-accent text-sm">{msg}</div>}

      {/* Teacher Attendance Marker */}
      {user?.role === "teacher" && subjects.length > 0 && (
        <form onSubmit={handleSaveSession} className="rounded-card border border-hairline bg-surface p-6 space-y-4">
          <h2 className="font-heading font-bold text-lg">Mark Class Attendance</h2>
          <div className="grid grid-cols-1 sm:grid-cols-4 gap-3">
            <select
              value={selectedIdx}
              onChange={(e) => setSelectedIdx(Number(e.target.value))}
              className="px-3.5 py-2.5 rounded-xl border border-hairline bg-canvas text-sm"
            >
              {subjects.map((s, idx) => (
                <option key={`${s.subject_id}-${idx}`} value={idx}>
                  {s.code} (Sec {s.section_name})
                </option>
              ))}
            </select>
            <input
              type="date"
              value={sessionDate}
              onChange={(e) => setSessionDate(e.target.value)}
              className="px-3.5 py-2.5 rounded-xl border border-hairline bg-canvas text-sm"
            />
            <input
              type="text"
              value={slotLabel}
              onChange={(e) => setSlotLabel(e.target.value)}
              placeholder="Slot (e.g. Lecture 1)"
              className="px-3.5 py-2.5 rounded-xl border border-hairline bg-canvas text-sm"
            />
            <input
              type="text"
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              placeholder="Topic covered"
              className="px-3.5 py-2.5 rounded-xl border border-hairline bg-canvas text-sm"
            />
          </div>

          <div className="divide-y divide-hairline border border-hairline rounded-xl overflow-hidden">
            {roster.map((stu) => (
              <div key={stu.student_id} className="px-4 py-2.5 flex items-center justify-between bg-canvas/50">
                <div>
                  <span className="font-medium text-sm">{stu.full_name}</span>
                  <span className="text-xs text-muted ml-2">{stu.roll_number}</span>
                </div>
                <select
                  value={statuses[stu.student_id] || "present"}
                  onChange={(e) => setStatuses({ ...statuses, [stu.student_id]: e.target.value })}
                  className="px-3 py-1.5 rounded-full border border-hairline bg-surface text-xs font-semibold"
                >
                  <option value="present">Present</option>
                  <option value="absent">Absent</option>
                  <option value="late">Late</option>
                  <option value="excused">Excused</option>
                </select>
              </div>
            ))}
          </div>

          <button
            type="submit"
            disabled={roster.length === 0}
            className="px-5 py-2.5 rounded-full bg-primary text-primary-fg text-sm font-semibold"
          >
            Save Attendance
          </button>
        </form>
      )}

      {/* Subject-wise Summary */}
      <div className="rounded-card border border-hairline bg-surface overflow-hidden">
        <div className="px-5 py-4 border-b border-hairline font-heading font-bold">Subject-wise Summary</div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-subtle text-xs uppercase text-muted">
              <tr>
                <th className="px-5 py-3">Student</th>
                <th className="px-5 py-3">Subject</th>
                <th className="px-5 py-3">Attended</th>
                <th className="px-5 py-3">Percentage</th>
                <th className="px-5 py-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-hairline">
              {summary.map((row, i) => (
                <tr key={`${row.student_id}-${row.subject_id}-${i}`}>
                  <td className="px-5 py-3.5 font-medium">{row.student_name}</td>
                  <td className="px-5 py-3.5">
                    {row.subject_code} — {row.subject_name}
                  </td>
                  <td className="px-5 py-3.5">
                    {row.attended_sessions} / {row.total_sessions}
                  </td>
                  <td className="px-5 py-3.5 font-semibold">{row.percentage}%</td>
                  <td className="px-5 py-3.5">
                    {row.below_threshold ? (
                      <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-red-500/15 text-red-600 dark:text-red-400 text-xs font-semibold">
                        <AlertTriangle className="h-3.5 w-3.5" /> Below {row.threshold_pct}%
                      </span>
                    ) : (
                      <span className="px-2.5 py-0.5 rounded-full bg-accent text-accent-fg text-xs font-semibold">
                        On Track
                      </span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Recent Sessions with Edit History Trigger */}
      {(user?.role === "teacher" || user?.role === "admin") && sessions.length > 0 && (
        <div className="rounded-card border border-hairline bg-surface p-5 space-y-4">
          <div className="flex items-center gap-2 font-heading font-bold">
            <History className="h-4 w-4 text-primary" /> Recent Sessions (Click status to edit with audit reason)
          </div>
          <div className="space-y-3">
            {sessions.slice(0, 5).map((sess) => (
              <div key={sess.id} className="p-4 rounded-xl bg-subtle space-y-2">
                <div className="flex items-center justify-between text-xs font-semibold">
                  <span>
                    {sess.session_date} • {sess.slot_label}
                  </span>
                  <span className="text-muted">{sess.topic_covered}</span>
                </div>
                <div className="flex flex-wrap gap-2">
                  {sess.records.map((rec) => (
                    <button
                      key={rec.record_id}
                      type="button"
                      onClick={() => handleEditRecord(rec.record_id, rec.status === "present" ? "absent" : "present")}
                      className="px-3 py-1 rounded-full border border-hairline bg-surface text-xs hover:border-primary"
                    >
                      {rec.student_name}: <strong className="capitalize">{rec.status}</strong>
                    </button>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
