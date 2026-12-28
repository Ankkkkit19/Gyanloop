import React, { useEffect, useState } from "react";
import { Upload } from "lucide-react";
import { apiFetch } from "../../lib/api";
import { useAuth } from "../../lib/auth";

interface SubjectOpt {
  subject_id: string;
  code: string;
  section_id: string | null;
  section_name: string;
}

interface AssignmentItem {
  id: string;
  subject_code: string;
  subject_name: string;
  title: string;
  description: string;
  due_at: string;
  max_marks: number;
  allow_resubmission: boolean;
  my_submission?: {
    id: string;
    attempt_no: number;
    file_name: string;
    is_late: boolean;
    marks_awarded: number | null;
    feedback: string | null;
    status: string;
  } | null;
}

interface SubmissionRow {
  id: string;
  student_name: string;
  attempt_no: number;
  file_name: string;
  is_late: boolean;
  marks_awarded: number | null;
  status: string;
}

export function AssignmentsPage() {
  const { user } = useAuth();
  const [assignments, setAssignments] = useState<AssignmentItem[]>([]);
  const [subjects, setSubjects] = useState<SubjectOpt[]>([]);
  const [subIdx, setSubIdx] = useState(0);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [dueAt, setDueAt] = useState("");
  const [maxMarks, setMaxMarks] = useState(20);
  const [submissions, setSubmissions] = useState<SubmissionRow[]>([]);
  const [activeAssignmentId, setActiveAssignmentId] = useState<string | null>(null);
  const [msg, setMsg] = useState("");

  const loadData = () => {
    apiFetch<AssignmentItem[]>("/assignments").then(setAssignments).catch(() => setAssignments([]));
    if (user?.role === "teacher") {
      apiFetch<SubjectOpt[]>("/academics/my-subjects").then(setSubjects).catch(() => setSubjects([]));
    }
  };

  useEffect(() => {
    loadData();
  }, [user?.role]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    const sub = subjects[subIdx];
    if (!sub || !sub.section_id) return;
    await apiFetch("/assignments", {
      method: "POST",
      body: JSON.stringify({
        subject_id: sub.subject_id,
        section_id: sub.section_id,
        title,
        description,
        due_at: new Date(dueAt).toISOString(),
        max_marks: maxMarks,
        allow_resubmission: true,
      }),
    });
    setTitle("");
    setDescription("");
    setMsg("Assignment published.");
    loadData();
  };

  const handleStudentSubmit = async (assignmentId: string, file: File) => {
    const form = new FormData();
    form.append("file", file);
    await apiFetch(`/assignments/${assignmentId}/submit`, { method: "POST", body: form });
    setMsg("Homework submitted.");
    loadData();
  };

  const openSubmissions = async (assignmentId: string) => {
    setActiveAssignmentId(assignmentId);
    const data = await apiFetch<SubmissionRow[]>(`/assignments/${assignmentId}/submissions`);
    setSubmissions(data);
  };

  const handleGrade = async (subId: string) => {
    const marksStr = window.prompt("Marks awarded:");
    if (!marksStr) return;
    const feedback = window.prompt("Feedback (optional):") || "";
    await apiFetch(`/assignments/submissions/${subId}/grade`, {
      method: "POST",
      body: JSON.stringify({
        marks_awarded: Number(marksStr),
        feedback,
        request_resubmission: false,
      }),
    });
    if (activeAssignmentId) openSubmissions(activeAssignmentId);
  };

  return (
    <div className="space-y-8">
      <div>
        <h1 className="font-heading text-2xl md:text-3xl font-bold">Homework &amp; Assignments</h1>
        <p className="text-sm text-muted mt-1">Deadlines, file submissions, late flags, and grading feedback.</p>
      </div>

      {msg && <div className="p-3 rounded-xl bg-accent/30 border border-accent text-sm">{msg}</div>}

      {user?.role === "teacher" && subjects.length > 0 && (
        <form onSubmit={handleCreate} className="rounded-card border border-hairline bg-surface p-6 space-y-4">
          <h2 className="font-heading font-bold text-lg">Create Assignment</h2>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <select
              value={subIdx}
              onChange={(e) => setSubIdx(Number(e.target.value))}
              className="px-3.5 py-2.5 rounded-xl border border-hairline bg-canvas text-sm"
            >
              {subjects.map((s, idx) => (
                <option key={`${s.subject_id}-${idx}`} value={idx}>
                  {s.code} (Sec {s.section_name})
                </option>
              ))}
            </select>
            <input
              required
              type="datetime-local"
              value={dueAt}
              onChange={(e) => setDueAt(e.target.value)}
              className="px-3.5 py-2.5 rounded-xl border border-hairline bg-canvas text-sm"
            />
            <input
              required
              type="number"
              min={1}
              value={maxMarks}
              onChange={(e) => setMaxMarks(Number(e.target.value))}
              placeholder="Max Marks"
              className="px-3.5 py-2.5 rounded-xl border border-hairline bg-canvas text-sm"
            />
          </div>
          <input
            required
            placeholder="Assignment title"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            className="w-full px-3.5 py-2.5 rounded-xl border border-hairline bg-canvas text-sm"
          />
          <textarea
            required
            rows={2}
            placeholder="Instructions..."
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            className="w-full px-3.5 py-2.5 rounded-xl border border-hairline bg-canvas text-sm"
          />
          <button type="submit" className="px-5 py-2.5 rounded-full bg-primary text-primary-fg text-sm font-semibold">
            Publish Assignment
          </button>
        </form>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {assignments.map((a) => (
          <div key={a.id} className="rounded-card border border-hairline bg-surface p-5 space-y-3 flex flex-col justify-between">
            <div className="space-y-2">
              <div className="flex items-center justify-between text-xs">
                <span className="px-2.5 py-0.5 rounded-full bg-subtle font-semibold">{a.subject_code}</span>
                <span className="text-muted">Due {new Date(a.due_at).toLocaleDateString()}</span>
              </div>
              <h3 className="font-heading font-bold text-lg">{a.title}</h3>
              <p className="text-sm text-muted">{a.description}</p>
            </div>

            <div className="pt-3 border-t border-hairline flex items-center justify-between gap-3">
              <span className="text-xs font-semibold">Max: {a.max_marks} marks</span>

              {user?.role === "student" && (
                <div className="flex items-center gap-2">
                  {a.my_submission && (
                    <span className="text-xs px-2.5 py-1 rounded-full bg-accent text-accent-fg font-semibold">
                      {a.my_submission.status}
                      {a.my_submission.is_late ? " (Late)" : ""}
                      {a.my_submission.marks_awarded !== null ? ` • ${a.my_submission.marks_awarded}/${a.max_marks}` : ""}
                    </span>
                  )}
                  <label className="inline-flex items-center gap-1.5 px-4 py-1.5 rounded-full bg-primary text-primary-fg text-xs font-semibold cursor-pointer">
                    <Upload className="h-3.5 w-3.5" />
                    {a.my_submission ? "Resubmit" : "Upload"}
                    <input
                      type="file"
                      className="hidden"
                      onChange={(e) => {
                        const f = e.target.files?.[0];
                        if (f) handleStudentSubmit(a.id, f);
                      }}
                    />
                  </label>
                </div>
              )}

              {(user?.role === "teacher" || user?.role === "admin") && (
                <button
                  type="button"
                  onClick={() => openSubmissions(a.id)}
                  className="px-4 py-1.5 rounded-full border border-hairline bg-subtle text-xs font-semibold hover:border-primary"
                >
                  View Submissions
                </button>
              )}
            </div>
          </div>
        ))}
      </div>

      {activeAssignmentId && (
        <div className="rounded-card border border-hairline bg-surface p-5 space-y-3">
          <h3 className="font-heading font-bold">Submissions</h3>
          {submissions.length === 0 ? (
            <p className="text-sm text-muted">No submissions yet.</p>
          ) : (
            <div className="divide-y divide-hairline">
              {submissions.map((s) => (
                <div key={s.id} className="py-3 flex items-center justify-between text-sm">
                  <div>
                    <span className="font-medium">{s.student_name}</span>
                    <span className="text-xs text-muted ml-2">
                      Attempt #{s.attempt_no} • {s.file_name} {s.is_late ? "(LATE)" : ""}
                    </span>
                  </div>
                  <div className="flex items-center gap-3">
                    <span className="text-xs font-semibold">
                      {s.marks_awarded !== null ? `${s.marks_awarded} marks` : s.status}
                    </span>
                    <button
                      type="button"
                      onClick={() => handleGrade(s.id)}
                      className="px-3.5 py-1 rounded-full bg-primary text-primary-fg text-xs font-semibold"
                    >
                      Grade
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
