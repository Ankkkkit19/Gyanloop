import { useEffect, useState } from "react";
import { Timer } from "lucide-react";
import { apiFetch } from "../../lib/api";
import { useAuth } from "../../lib/auth";

interface QuizItem {
  id: string;
  subject_code: string;
  subject_name: string;
  title: string;
  duration_minutes: number;
  my_attempt?: { score: number; max_score: number; status: string } | null;
}

interface ActiveQuiz {
  quizId: string;
  attemptId: string;
  secondsLeft: number;
  questions: { id: string; question_text: string; options: string[]; marks: number }[];
}

export function QuizzesPage() {
  const { user } = useAuth();
  const [quizzes, setQuizzes] = useState<QuizItem[]>([]);
  const [active, setActive] = useState<ActiveQuiz | null>(null);
  const [answers, setAnswers] = useState<Record<string, number>>({});
  const [resultMsg, setResultMsg] = useState("");

  const load = () => {
    apiFetch<QuizItem[]>("/quizzes").then(setQuizzes).catch(() => setQuizzes([]));
  };

  useEffect(() => {
    load();
  }, []);

  useEffect(() => {
    if (!active) return;
    if (active.secondsLeft <= 0) {
      void submitQuiz();
      return;
    }
    const id = window.setTimeout(() => {
      setActive((prev) => (prev ? { ...prev, secondsLeft: prev.secondsLeft - 1 } : null));
    }, 1000);
    return () => window.clearTimeout(id);
  }, [active]);

  const startQuiz = async (qz: QuizItem) => {
    setResultMsg("");
    const data = await apiFetch<{
      attempt_id: string;
      duration_minutes: number;
      questions: { id: string; question_text: string; options: string[]; marks: number }[];
    }>(`/quizzes/${qz.id}/start`, { method: "POST" });
    setAnswers({});
    setActive({
      quizId: qz.id,
      attemptId: data.attempt_id,
      secondsLeft: data.duration_minutes * 60,
      questions: data.questions,
    });
  };

  const submitQuiz = async () => {
    if (!active) return;
    const res = await apiFetch<{ score: number; max_score: number }>(`/quizzes/${active.quizId}/submit`, {
      method: "POST",
      body: JSON.stringify({ attempt_id: active.attemptId, answers }),
    });
    setActive(null);
    setResultMsg(`Quiz submitted! Score: ${res.score} / ${res.max_score}`);
    load();
  };

  const formatTimer = (secs: number) => {
    const m = Math.floor(secs / 60);
    const s = secs % 60;
    return `${m}:${String(s).padStart(2, "0")}`;
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-heading text-2xl md:text-3xl font-bold">Quizzes &amp; Question Bank</h1>
        <p className="text-sm text-muted mt-1">Timed MCQ assessments with instant auto-grading.</p>
      </div>

      {resultMsg && <div className="p-3 rounded-xl bg-accent/30 border border-accent text-sm font-semibold">{resultMsg}</div>}

      {active ? (
        <div className="rounded-card border border-hairline bg-surface p-6 space-y-6">
          <div className="flex items-center justify-between border-b border-hairline pb-4">
            <h2 className="font-heading font-bold text-lg">Quiz in Progress</h2>
            <span className="inline-flex items-center gap-1.5 px-3.5 py-1 rounded-full bg-accent text-accent-fg text-sm font-bold">
              <Timer className="h-4 w-4" /> {formatTimer(active.secondsLeft)}
            </span>
          </div>

          <div className="space-y-5">
            {active.questions.map((q, idx) => (
              <div key={q.id} className="p-4 rounded-xl bg-subtle space-y-2.5">
                <p className="font-medium text-sm">
                  {idx + 1}. {q.question_text} <span className="text-xs text-muted">({q.marks}m)</span>
                </p>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                  {q.options.map((opt, optIdx) => (
                    <label
                      key={optIdx}
                      className={`flex items-center gap-2 px-3.5 py-2 rounded-xl border text-sm cursor-pointer ${
                        answers[q.id] === optIdx
                          ? "border-primary bg-primary/10 font-semibold"
                          : "border-hairline bg-surface"
                      }`}
                    >
                      <input
                        type="radio"
                        name={q.id}
                        checked={answers[q.id] === optIdx}
                        onChange={() => setAnswers({ ...answers, [q.id]: optIdx })}
                      />
                      {opt}
                    </label>
                  ))}
                </div>
              </div>
            ))}
          </div>

          <button
            type="button"
            onClick={submitQuiz}
            className="px-6 py-2.5 rounded-full bg-primary text-primary-fg text-sm font-semibold"
          >
            Submit Quiz
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {quizzes.map((qz) => (
            <div key={qz.id} className="rounded-card border border-hairline bg-surface p-5 space-y-3">
              <div className="flex items-center justify-between text-xs">
                <span className="px-2.5 py-0.5 rounded-full bg-subtle font-semibold">{qz.subject_code}</span>
                <span className="text-muted">{qz.duration_minutes} mins</span>
              </div>
              <h3 className="font-heading font-bold text-lg">{qz.title}</h3>
              <div className="pt-2 flex items-center justify-between">
                {qz.my_attempt ? (
                  <span className="px-3 py-1 rounded-full bg-accent text-accent-fg text-xs font-semibold">
                    Score: {qz.my_attempt.score} / {qz.my_attempt.max_score}
                  </span>
                ) : (
                  <span className="text-xs text-muted">{qz.subject_name}</span>
                )}
                {user?.role === "student" && (
                  <button
                    type="button"
                    onClick={() => startQuiz(qz)}
                    className="px-4 py-1.5 rounded-full bg-primary text-primary-fg text-xs font-semibold"
                  >
                    {qz.my_attempt ? "Retake" : "Start Quiz"}
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
