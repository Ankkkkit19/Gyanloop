import { useEffect, useState } from "react";
import { Printer } from "lucide-react";
import { apiFetch } from "../../lib/api";
import { useAuth } from "../../lib/auth";

interface ExamItem {
  id: string;
  name: string;
  exam_type: string;
  start_date: string;
  end_date: string;
  is_published: boolean;
}

interface MarksheetResponse {
  student: { id: string; full_name: string; email: string } | null;
  cgpa: number;
  total_credits: number;
  records: {
    exam_name: string;
    semester: string;
    subject_code: string;
    subject_name: string;
    credits: number;
    internal_marks: number;
    external_marks: number;
    total_marks: number;
    max_marks: number;
    grade_letter: string;
    grade_points: number;
  }[];
}

export function ExamsPage() {
  const { user } = useAuth();
  const [exams, setExams] = useState<ExamItem[]>([]);
  const [marksheet, setMarksheet] = useState<MarksheetResponse | null>(null);

  const loadData = () => {
    apiFetch<ExamItem[]>("/exams").then(setExams).catch(() => setExams([]));
    if (user?.role === "student" || user?.role === "parent") {
      apiFetch<MarksheetResponse>("/exams/marksheet").then(setMarksheet).catch(() => setMarksheet(null));
    }
  };

  useEffect(() => {
    loadData();
  }, [user?.role]);

  const togglePublish = async (exam: ExamItem) => {
    await apiFetch(`/exams/${exam.id}/publish?publish=${!exam.is_published}`, { method: "POST" });
    loadData();
  };

  return (
    <div className="space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 print:hidden">
        <div>
          <h1 className="font-heading text-2xl md:text-3xl font-bold">Exams &amp; Results</h1>
          <p className="text-sm text-muted mt-1">Internal &amp; external marks, CGPA, and printable marksheets.</p>
        </div>
        {marksheet && marksheet.records.length > 0 && (
          <button
            type="button"
            onClick={() => window.print()}
            className="self-start inline-flex items-center gap-2 px-5 py-2.5 rounded-full bg-primary text-primary-fg text-sm font-semibold"
          >
            <Printer className="h-4 w-4" /> Print Marksheet
          </button>
        )}
      </div>

      {/* Exams List */}
      <div className="rounded-card border border-hairline bg-surface overflow-hidden print:hidden">
        <div className="px-5 py-4 border-b border-hairline font-heading font-bold">Scheduled &amp; Published Exams</div>
        <div className="divide-y divide-hairline">
          {exams.map((ex) => (
            <div key={ex.id} className="px-5 py-3.5 flex items-center justify-between text-sm">
              <div>
                <p className="font-semibold">{ex.name}</p>
                <p className="text-xs text-muted capitalize">
                  {ex.exam_type} • {ex.start_date} to {ex.end_date}
                </p>
              </div>
              <div className="flex items-center gap-3">
                <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-accent text-accent-fg">
                  {ex.is_published ? "Published" : "Draft"}
                </span>
                {user?.role === "admin" && (
                  <button
                    type="button"
                    onClick={() => togglePublish(ex)}
                    className="px-3.5 py-1 rounded-full border border-hairline bg-subtle text-xs font-semibold"
                  >
                    {ex.is_published ? "Unpublish" : "Publish"}
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Printable Marksheet */}
      {marksheet && (
        <div className="rounded-card border border-hairline bg-surface p-6 space-y-5">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 border-b border-hairline pb-4">
            <div>
              <h2 className="font-heading text-xl font-bold">Gyanloop Official Marksheet</h2>
              <p className="text-sm text-muted">
                {marksheet.student?.full_name} • {marksheet.student?.email}
              </p>
            </div>
            <div className="px-4 py-2 rounded-card bg-accent text-accent-fg text-center">
              <span className="text-xs font-semibold block">CGPA</span>
              <span className="font-heading text-2xl font-bold">{marksheet.cgpa.toFixed(2)}</span>
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-subtle text-xs uppercase text-muted">
                <tr>
                  <th className="px-4 py-3">Subject</th>
                  <th className="px-4 py-3">Internal</th>
                  <th className="px-4 py-3">External</th>
                  <th className="px-4 py-3">Total</th>
                  <th className="px-4 py-3">Grade</th>
                  <th className="px-4 py-3">Points</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-hairline">
                {marksheet.records.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="px-4 py-6 text-center text-muted">
                      No published exam marks available yet.
                    </td>
                  </tr>
                ) : (
                  marksheet.records.map((r, i) => (
                    <tr key={`${r.subject_code}-${i}`}>
                      <td className="px-4 py-3 font-medium">
                        {r.subject_code} — {r.subject_name}
                      </td>
                      <td className="px-4 py-3">{r.internal_marks}</td>
                      <td className="px-4 py-3">{r.external_marks}</td>
                      <td className="px-4 py-3 font-semibold">
                        {r.total_marks} / {r.max_marks}
                      </td>
                      <td className="px-4 py-3 font-bold text-primary">{r.grade_letter}</td>
                      <td className="px-4 py-3">{r.grade_points}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
