import React, { useEffect, useState } from "react";
import { CheckCircle2, MessageSquare, Send } from "lucide-react";
import { apiFetch } from "../../lib/api";
import { useAuth } from "../../lib/auth";

interface DoubtThread {
  id: string;
  subject_code: string;
  title: string;
  body: string;
  author_name: string;
  is_resolved: boolean;
  replies: { id: string; author_name: string; is_teacher_reply: boolean; body: string }[];
}

interface Contact {
  id: string;
  full_name: string;
  role: string;
}

interface Conversation {
  id: string;
  other_user: { id: string; full_name: string; role: string };
  messages: { id: string; sender_name: string; body: string; created_at: string }[];
}

export function CommunityPage() {
  const { user } = useAuth();
  const [doubts, setDoubts] = useState<DoubtThread[]>([]);
  const [replyText, setReplyText] = useState<Record<string, string>>({});
  const [contacts, setContacts] = useState<Contact[]>([]);
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [recipientId, setRecipientId] = useState("");
  const [dmText, setDmText] = useState("");

  const load = () => {
    apiFetch<DoubtThread[]>("/doubts").then(setDoubts).catch(() => setDoubts([]));
    apiFetch<Contact[]>("/messages/contacts").then((c) => {
      setContacts(c);
      if (c.length > 0 && !recipientId) setRecipientId(c[0].id);
    });
    apiFetch<Conversation[]>("/messages/conversations").then(setConversations).catch(() => setConversations([]));
  };

  useEffect(() => {
    load();
  }, []);

  const handleReply = async (threadId: string) => {
    const body = (replyText[threadId] || "").trim();
    if (!body) return;
    await apiFetch(`/doubts/${threadId}/replies`, { method: "POST", body: JSON.stringify({ body }) });
    setReplyText({ ...replyText, [threadId]: "" });
    load();
  };

  const handleResolve = async (threadId: string) => {
    await apiFetch(`/doubts/${threadId}/resolve`, { method: "POST" });
    load();
  };

  const handleSendDm = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!recipientId || !dmText.trim()) return;
    await apiFetch("/messages/send", {
      method: "POST",
      body: JSON.stringify({ recipient_id: recipientId, body: dmText.trim() }),
    });
    setDmText("");
    load();
  };

  return (
    <div className="space-y-8">
      <div>
        <h1 className="font-heading text-2xl md:text-3xl font-bold">Doubt Forum &amp; Messaging</h1>
        <p className="text-sm text-muted mt-1">Subject Q&amp;A threads and direct teacher–student messaging.</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Doubt Forum */}
        <div className="space-y-4">
          <h2 className="font-heading font-bold text-lg">Doubt Forum</h2>
          {doubts.map((d) => (
            <div key={d.id} className="rounded-card border border-hairline bg-surface p-5 space-y-3">
              <div className="flex items-center justify-between text-xs">
                <span className="px-2.5 py-0.5 rounded-full bg-subtle font-semibold">{d.subject_code}</span>
                {d.is_resolved ? (
                  <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-accent text-accent-fg font-semibold">
                    <CheckCircle2 className="h-3.5 w-3.5" /> Resolved
                  </span>
                ) : (
                  (user?.role === "teacher" || user?.role === "admin") && (
                    <button
                      type="button"
                      onClick={() => handleResolve(d.id)}
                      className="text-primary hover:underline font-semibold"
                    >
                      Mark Resolved
                    </button>
                  )
                )}
              </div>
              <h3 className="font-heading font-bold">{d.title}</h3>
              <p className="text-sm text-muted">{d.body}</p>

              <div className="space-y-2 pt-2 border-t border-hairline">
                {d.replies.map((r) => (
                  <div key={r.id} className="p-2.5 rounded-xl bg-subtle text-xs">
                    <span className="font-semibold">{r.author_name}</span>
                    {r.is_teacher_reply && (
                      <span className="ml-1.5 px-2 py-0.5 rounded-full bg-primary text-primary-fg text-[10px]">
                        Faculty
                      </span>
                    )}
                    <p className="mt-1 text-ink">{r.body}</p>
                  </div>
                ))}
                <div className="flex gap-2 pt-1">
                  <input
                    placeholder="Write a reply..."
                    value={replyText[d.id] || ""}
                    onChange={(e) => setReplyText({ ...replyText, [d.id]: e.target.value })}
                    className="flex-1 px-3 py-1.5 rounded-full border border-hairline bg-canvas text-xs outline-none"
                  />
                  <button
                    type="button"
                    onClick={() => handleReply(d.id)}
                    className="px-4 py-1.5 rounded-full bg-primary text-primary-fg text-xs font-semibold"
                  >
                    Reply
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>

        {/* Direct Messaging */}
        <div className="space-y-4">
          <h2 className="font-heading font-bold text-lg flex items-center gap-2">
            <MessageSquare className="h-4 w-4 text-primary" /> Teacher–Student Messages
          </h2>

          <form onSubmit={handleSendDm} className="rounded-card border border-hairline bg-surface p-5 space-y-3">
            <select
              value={recipientId}
              onChange={(e) => setRecipientId(e.target.value)}
              className="w-full px-3.5 py-2 rounded-xl border border-hairline bg-canvas text-sm"
            >
              {contacts.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.full_name} ({c.role})
                </option>
              ))}
            </select>
            <div className="flex gap-2">
              <input
                required
                placeholder="Send a direct message..."
                value={dmText}
                onChange={(e) => setDmText(e.target.value)}
                className="flex-1 px-3.5 py-2 rounded-full border border-hairline bg-canvas text-sm outline-none"
              />
              <button
                type="submit"
                className="px-4 py-2 rounded-full bg-primary text-primary-fg text-sm font-semibold inline-flex items-center gap-1"
              >
                <Send className="h-3.5 w-3.5" /> Send
              </button>
            </div>
          </form>

          <div className="space-y-3">
            {conversations.map((conv) => (
              <div key={conv.id} className="rounded-card border border-hairline bg-surface p-4 space-y-2">
                <p className="font-heading font-bold text-sm">
                  {conv.other_user.full_name}{" "}
                  <span className="text-xs text-muted capitalize">({conv.other_user.role})</span>
                </p>
                <div className="space-y-1.5 max-h-48 overflow-y-auto">
                  {conv.messages.map((m) => (
                    <div key={m.id} className="p-2.5 rounded-xl bg-subtle text-xs">
                      <span className="font-semibold">{m.sender_name}: </span>
                      <span>{m.body}</span>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
