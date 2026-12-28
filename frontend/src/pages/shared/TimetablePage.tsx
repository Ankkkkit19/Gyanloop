import { useEffect, useState } from "react";
import { Calendar } from "lucide-react";
import { apiFetch } from "../../lib/api";

interface ScheduleSlot {
  id: string;
  day_name: string;
  start_time: string;
  end_time: string;
  room: string;
  subject_code: string;
  subject_name: string;
  section_name: string;
  teacher_name: string;
  upcoming_substitution: { sub_date: string; status: string; reason: string } | null;
}

export function TimetablePage() {
  const [slots, setSlots] = useState<ScheduleSlot[]>([]);

  useEffect(() => {
    apiFetch<ScheduleSlot[]>("/timetable/my-schedule").then(setSlots).catch(() => setSlots([]));
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-heading text-2xl md:text-3xl font-bold">Timetable &amp; Substitutions</h1>
        <p className="text-sm text-muted mt-1">Weekly class schedule and live substitution updates.</p>
      </div>

      <div className="rounded-card border border-hairline bg-surface overflow-hidden">
        <div className="px-5 py-4 border-b border-hairline flex items-center gap-2 font-heading font-bold">
          <Calendar className="h-4 w-4 text-primary" /> Weekly Schedule
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-subtle text-xs uppercase text-muted">
              <tr>
                <th className="px-5 py-3">Day</th>
                <th className="px-5 py-3">Time</th>
                <th className="px-5 py-3">Subject</th>
                <th className="px-5 py-3">Room</th>
                <th className="px-5 py-3">Teacher</th>
                <th className="px-5 py-3">Substitution</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-hairline">
              {slots.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-5 py-6 text-center text-muted">
                    No timetable slots scheduled yet.
                  </td>
                </tr>
              ) : (
                slots.map((s) => (
                  <tr key={s.id}>
                    <td className="px-5 py-3.5 font-semibold">{s.day_name}</td>
                    <td className="px-5 py-3.5 font-mono text-xs">
                      {s.start_time} – {s.end_time}
                    </td>
                    <td className="px-5 py-3.5">
                      {s.subject_code} — {s.subject_name} (Sec {s.section_name})
                    </td>
                    <td className="px-5 py-3.5">{s.room}</td>
                    <td className="px-5 py-3.5">{s.teacher_name}</td>
                    <td className="px-5 py-3.5">
                      {s.upcoming_substitution ? (
                        <span className="px-2.5 py-0.5 rounded-full bg-accent text-accent-fg text-xs font-semibold">
                          {s.upcoming_substitution.sub_date}: {s.upcoming_substitution.status}
                        </span>
                      ) : (
                        <span className="text-xs text-muted">Regular</span>
                      )}
                    </td>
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
