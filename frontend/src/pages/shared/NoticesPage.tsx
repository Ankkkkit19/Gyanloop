import React, { useEffect, useState } from "react";
import { Bell, Check, Pin } from "lucide-react";
import { apiFetch } from "../../lib/api";
import { useAuth } from "../../lib/auth";

interface NoticeItem {
  id: string;
  title: string;
  body: string;
  audience_role: string;
  is_pinned: boolean;
  author_name: string;
  is_read: boolean;
  created_at: string;
}

interface NotificationItem {
  id: string;
  title: string;
  body: string;
  is_read: boolean;
  email_sent: boolean;
  created_at: string;
}

export function NoticesPage() {
  const { user } = useAuth();
  const [notices, setNotices] = useState<NoticeItem[]>([]);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const [sendEmail, setSendEmail] = useState(false);

  const load = () => {
    apiFetch<NoticeItem[]>("/notices").then(setNotices).catch(() => setNotices([]));
    apiFetch<NotificationItem[]>("/notifications").then(setNotifications).catch(() => setNotifications([]));
  };

  useEffect(() => {
    load();
  }, []);

  const handlePublish = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiFetch("/notices", {
      method: "POST",
      body: JSON.stringify({ title, body, audience_role: "all", is_pinned: false, send_email: sendEmail }),
    });
    setTitle("");
    setBody("");
    load();
  };

  const markNoticeRead = async (id: string) => {
    await apiFetch(`/notices/${id}/read`, { method: "POST" });
    load();
  };

  const markNotifRead = async (id: string) => {
    await apiFetch(`/notifications/${id}/read`, { method: "POST" });
    load();
  };

  return (
    <div className="space-y-8">
      <div>
        <h1 className="font-heading text-2xl md:text-3xl font-bold">Notices &amp; Notifications</h1>
        <p className="text-sm text-muted mt-1">Official announcements with read tracking and in-app alerts.</p>
      </div>

      {(user?.role === "admin" || user?.role === "teacher") && (
        <form onSubmit={handlePublish} className="rounded-card border border-hairline bg-surface p-6 space-y-4">
          <h2 className="font-heading font-bold text-lg">Post a Notice</h2>
          <input
            required
            placeholder="Notice title"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            className="w-full px-3.5 py-2.5 rounded-xl border border-hairline bg-canvas text-sm"
          />
          <textarea
            required
            rows={2}
            placeholder="Notice details..."
            value={body}
            onChange={(e) => setBody(e.target.value)}
            className="w-full px-3.5 py-2.5 rounded-xl border border-hairline bg-canvas text-sm"
          />
          <div className="flex items-center justify-between">
            <label className="inline-flex items-center gap-2 text-xs font-medium cursor-pointer">
              <input type="checkbox" checked={sendEmail} onChange={(e) => setSendEmail(e.target.checked)} />
              Also send email notifications
            </label>
            <button type="submit" className="px-5 py-2 rounded-full bg-primary text-primary-fg text-sm font-semibold">
              Publish Notice
            </button>
          </div>
        </form>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-4">
          <h2 className="font-heading font-bold text-lg">Campus Notices</h2>
          {notices.map((n) => (
            <div key={n.id} className="rounded-card border border-hairline bg-surface p-5 space-y-2">
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  {n.is_pinned && <Pin className="h-3.5 w-3.5 text-primary" />}
                  <h3 className="font-heading font-bold">{n.title}</h3>
                </div>
                {!n.is_read ? (
                  <button
                    type="button"
                    onClick={() => markNoticeRead(n.id)}
                    className="inline-flex items-center gap-1 px-3 py-1 rounded-full bg-accent text-accent-fg text-xs font-semibold"
                  >
                    <Check className="h-3 w-3" /> Mark Read
                  </button>
                ) : (
                  <span className="text-xs text-muted">Read</span>
                )}
              </div>
              <p className="text-sm text-muted">{n.body}</p>
              <p className="text-xs text-muted pt-1">
                By {n.author_name} • {new Date(n.created_at).toLocaleDateString()}
              </p>
            </div>
          ))}
        </div>

        <div className="space-y-4">
          <h2 className="font-heading font-bold text-lg flex items-center gap-2">
            <Bell className="h-4 w-4 text-primary" /> Notifications
          </h2>
          <div className="rounded-card border border-hairline bg-surface divide-y divide-hairline">
            {notifications.length === 0 ? (
              <p className="p-4 text-xs text-muted">No notifications yet.</p>
            ) : (
              notifications.map((nf) => (
                <div key={nf.id} className="p-4 space-y-1">
                  <div className="flex items-center justify-between gap-2">
                    <span className={`text-sm font-semibold ${nf.is_read ? "text-muted" : "text-ink"}`}>
                      {nf.title}
                    </span>
                    {!nf.is_read && (
                      <button
                        type="button"
                        onClick={() => markNotifRead(nf.id)}
                        className="text-xs text-primary hover:underline"
                      >
                        Read
                      </button>
                    )}
                  </div>
                  <p className="text-xs text-muted">{nf.body}</p>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
