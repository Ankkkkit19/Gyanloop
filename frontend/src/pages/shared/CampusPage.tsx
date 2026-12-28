import React, { useEffect, useState } from "react";
import { CalendarDays, Printer, Receipt } from "lucide-react";
import { apiFetch } from "../../lib/api";
import { useAuth } from "../../lib/auth";

interface LeaveItem {
  id: string;
  student_name: string;
  from_date: string;
  to_date: string;
  reason: string;
  status: string;
}

interface EventItem {
  id: string;
  title: string;
  event_type: string;
  start_date: string;
  end_date: string;
  description: string | null;
}

interface FeeItem {
  id: string;
  student_name: string;
  fee_head: string;
  amount_due: number;
  amount_paid: number;
  due_date: string;
  status: string;
  receipt_number: string | null;
}

export function CampusPage() {
  const { user } = useAuth();
  const [leaves, setLeaves] = useState<LeaveItem[]>([]);
  const [events, setEvents] = useState<EventItem[]>([]);
  const [fees, setFees] = useState<FeeItem[]>([]);
  const [fromDate, setFromDate] = useState("");
  const [toDate, setToDate] = useState("");
  const [reason, setReason] = useState("");
  const [msg, setMsg] = useState("");

  const load = () => {
    apiFetch<LeaveItem[]>("/leaves").then(setLeaves).catch(() => setLeaves([]));
    apiFetch<EventItem[]>("/calendar/events").then(setEvents).catch(() => setEvents([]));
    if (user?.role !== "teacher") {
      apiFetch<FeeItem[]>("/fees").then(setFees).catch(() => setFees([]));
    }
  };

  useEffect(() => {
    load();
  }, [user?.role]);

  const applyLeave = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiFetch("/leaves", {
      method: "POST",
      body: JSON.stringify({ from_date: fromDate, to_date: toDate, reason }),
    });
    setReason("");
    setMsg("Leave application submitted.");
    load();
  };

  const reviewLeave = async (id: string, status: "approved" | "rejected") => {
    const res = await apiFetch<{ excused_records: number }>(`/leaves/${id}/review`, {
      method: "POST",
      body: JSON.stringify({ status }),
    });
    setMsg(`Leave ${status}. Updated ${res.excused_records} attendance records to excused.`);
    load();
  };

  return (
    <div className="space-y-8">
      <div>
        <h1 className="font-heading text-2xl md:text-3xl font-bold">Leaves, Calendar &amp; Fees</h1>
        <p className="text-sm text-muted mt-1">Leave requests linked to attendance, academic events, and fee receipts.</p>
      </div>

      {msg && <div className="p-3 rounded-xl bg-accent/30 border border-accent text-sm">{msg}</div>}

      {/* Leave Applications */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="rounded-card border border-hairline bg-surface p-6 space-y-4">
          <h2 className="font-heading font-bold text-lg">Leave Applications</h2>
          {user?.role === "student" && (
            <form onSubmit={applyLeave} className="space-y-3 pb-4 border-b border-hairline">
              <div className="grid grid-cols-2 gap-3">
                <input
                  type="date"
                  required
                  value={fromDate}
                  onChange={(e) => setFromDate(e.target.value)}
                  className="px-3 py-2 rounded-xl border border-hairline bg-canvas text-sm"
                />
                <input
                  type="date"
                  required
                  value={toDate}
                  onChange={(e) => setToDate(e.target.value)}
                  className="px-3 py-2 rounded-xl border border-hairline bg-canvas text-sm"
                />
              </div>
              <input
                required
                placeholder="Reason for leave..."
                value={reason}
                onChange={(e) => setReason(e.target.value)}
                className="w-full px-3.5 py-2 rounded-xl border border-hairline bg-canvas text-sm"
              />
              <button type="submit" className="px-5 py-2 rounded-full bg-primary text-primary-fg text-xs font-semibold">
                Apply for Leave
              </button>
            </form>
          )}

          <div className="space-y-2.5">
            {leaves.map((lv) => (
              <div key={lv.id} className="p-3.5 rounded-xl bg-subtle flex items-center justify-between gap-3 text-sm">
                <div>
                  <p className="font-semibold">
                    {lv.student_name} ({lv.from_date} to {lv.to_date})
                  </p>
                  <p className="text-xs text-muted">{lv.reason}</p>
                </div>
                <div className="flex items-center gap-2">
                  <span className="px-2.5 py-0.5 rounded-full bg-surface border border-hairline text-xs capitalize font-semibold">
                    {lv.status}
                  </span>
                  {(user?.role === "admin" || user?.role === "teacher") && lv.status === "pending" && (
                    <>
                      <button
                        type="button"
                        onClick={() => reviewLeave(lv.id, "approved")}
                        className="px-3 py-1 rounded-full bg-accent text-accent-fg text-xs font-semibold"
                      >
                        Approve
                      </button>
                      <button
                        type="button"
                        onClick={() => reviewLeave(lv.id, "rejected")}
                        className="px-3 py-1 rounded-full border border-hairline text-xs"
                      >
                        Reject
                      </button>
                    </>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Academic Calendar */}
        <div className="rounded-card border border-hairline bg-surface p-6 space-y-4">
          <h2 className="font-heading font-bold text-lg flex items-center gap-2">
            <CalendarDays className="h-4 w-4 text-primary" /> Academic Calendar
          </h2>
          <div className="space-y-3">
            {events.map((ev) => (
              <div key={ev.id} className="p-3.5 rounded-xl bg-subtle space-y-1">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-sm">{ev.title}</span>
                  <span className="px-2.5 py-0.5 rounded-full bg-accent text-accent-fg text-xs capitalize font-semibold">
                    {ev.event_type}
                  </span>
                </div>
                <p className="text-xs text-muted">
                  {ev.start_date} – {ev.end_date}
                </p>
                {ev.description && <p className="text-xs text-muted">{ev.description}</p>}
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Fee Status & Receipts */}
      {user?.role !== "teacher" && (
        <div className="rounded-card border border-hairline bg-surface p-6 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="font-heading font-bold text-lg flex items-center gap-2">
              <Receipt className="h-4 w-4 text-primary" /> Fee Status &amp; Receipts
            </h2>
            <button
              type="button"
              onClick={() => window.print()}
              className="inline-flex items-center gap-1.5 px-4 py-1.5 rounded-full border border-hairline bg-subtle text-xs font-semibold print:hidden"
            >
              <Printer className="h-3.5 w-3.5" /> Print Receipt
            </button>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-subtle text-xs uppercase text-muted">
                <tr>
                  <th className="px-4 py-3">Fee Head</th>
                  <th className="px-4 py-3">Due</th>
                  <th className="px-4 py-3">Paid</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Receipt #</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-hairline">
                {fees.map((f) => (
                  <tr key={f.id}>
                    <td className="px-4 py-3 font-medium">{f.fee_head}</td>
                    <td className="px-4 py-3">₹{f.amount_due.toLocaleString()}</td>
                    <td className="px-4 py-3">₹{f.amount_paid.toLocaleString()}</td>
                    <td className="px-4 py-3 capitalize font-semibold">{f.status}</td>
                    <td className="px-4 py-3 font-mono text-xs">{f.receipt_number || "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
