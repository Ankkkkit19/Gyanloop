import React, { useEffect, useState } from "react";
import { ExternalLink, FileText, Upload } from "lucide-react";
import { apiFetch, getAccessToken } from "../../lib/api";
import { useAuth } from "../../lib/auth";

interface MaterialItem {
  id: string;
  subject_code: string;
  subject_name: string;
  unit_number: number;
  unit_title: string;
  title: string;
  description: string | null;
  material_type: string;
  file_name: string | null;
  external_url: string | null;
}

interface SubjectOpt {
  subject_id: string;
  code: string;
  name: string;
}

export function MaterialsPage() {
  const { user } = useAuth();
  const [materials, setMaterials] = useState<MaterialItem[]>([]);
  const [subjects, setSubjects] = useState<SubjectOpt[]>([]);
  const [subjectId, setSubjectId] = useState("");
  const [unitNumber, setUnitNumber] = useState(1);
  const [unitTitle, setUnitTitle] = useState("");
  const [title, setTitle] = useState("");
  const [externalUrl, setExternalUrl] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [msg, setMsg] = useState("");

  const load = () => {
    apiFetch<MaterialItem[]>("/materials").then(setMaterials).catch(() => setMaterials([]));
    if (user?.role === "teacher" || user?.role === "admin") {
      apiFetch<SubjectOpt[]>("/academics/my-subjects").then((list) => {
        setSubjects(list);
        if (list.length > 0 && !subjectId) setSubjectId(list[0].subject_id);
      });
    }
  };

  useEffect(() => {
    load();
  }, [user?.role]);

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    const form = new FormData();
    form.append("subject_id", subjectId);
    form.append("unit_number", String(unitNumber));
    form.append("unit_title", unitTitle);
    form.append("title", title);
    form.append("material_type", file ? "pdf" : "video_link");
    if (externalUrl) form.append("external_url", externalUrl);
    if (file) form.append("file", file);

    await apiFetch("/materials", { method: "POST", body: form });
    setTitle("");
    setUnitTitle("");
    setExternalUrl("");
    setFile(null);
    setMsg("Study material added.");
    load();
  };

  const handleDownload = async (m: MaterialItem) => {
    const base = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";
    const res = await fetch(`${base}/materials/${m.id}/download`, {
      headers: { Authorization: `Bearer ${getAccessToken()}` },
      credentials: "include",
    });
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = m.file_name || "material";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-8">
      <div>
        <h1 className="font-heading text-2xl md:text-3xl font-bold">Study Materials</h1>
        <p className="text-sm text-muted mt-1">Unit-wise notes, slides, and reference links.</p>
      </div>

      {msg && <div className="p-3 rounded-xl bg-accent/30 border border-accent text-sm">{msg}</div>}

      {(user?.role === "teacher" || user?.role === "admin") && subjects.length > 0 && (
        <form onSubmit={handleUpload} className="rounded-card border border-hairline bg-surface p-6 space-y-4">
          <h2 className="font-heading font-bold text-lg">Add Unit Material</h2>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <select
              value={subjectId}
              onChange={(e) => setSubjectId(e.target.value)}
              className="px-3.5 py-2.5 rounded-xl border border-hairline bg-canvas text-sm"
            >
              {subjects.map((s, i) => (
                <option key={`${s.subject_id}-${i}`} value={s.subject_id}>
                  {s.code} — {s.name}
                </option>
              ))}
            </select>
            <input
              type="number"
              min={1}
              value={unitNumber}
              onChange={(e) => setUnitNumber(Number(e.target.value))}
              placeholder="Unit #"
              className="px-3.5 py-2.5 rounded-xl border border-hairline bg-canvas text-sm"
            />
            <input
              required
              value={unitTitle}
              onChange={(e) => setUnitTitle(e.target.value)}
              placeholder="Unit Title"
              className="px-3.5 py-2.5 rounded-xl border border-hairline bg-canvas text-sm"
            />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <input
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Material Title"
              className="px-3.5 py-2.5 rounded-xl border border-hairline bg-canvas text-sm"
            />
            <input
              type="url"
              value={externalUrl}
              onChange={(e) => setExternalUrl(e.target.value)}
              placeholder="External Link (optional)"
              className="px-3.5 py-2.5 rounded-xl border border-hairline bg-canvas text-sm"
            />
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <label className="inline-flex items-center gap-2 px-4 py-2 rounded-full border border-hairline bg-subtle text-xs font-semibold cursor-pointer">
              <Upload className="h-3.5 w-3.5" />
              {file ? file.name : "Attach PDF/Doc (optional)"}
              <input type="file" className="hidden" onChange={(e) => setFile(e.target.files?.[0] || null)} />
            </label>
            <button type="submit" className="px-5 py-2 rounded-full bg-primary text-primary-fg text-sm font-semibold">
              Publish Material
            </button>
          </div>
        </form>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {materials.map((m) => (
          <div key={m.id} className="rounded-card border border-hairline bg-surface p-5 space-y-3">
            <div className="flex items-center justify-between text-xs">
              <span className="px-2.5 py-0.5 rounded-full bg-accent text-accent-fg font-semibold">
                {m.subject_code} • Unit {m.unit_number}
              </span>
              <span className="text-muted">{m.unit_title}</span>
            </div>
            <h3 className="font-heading font-bold text-base">{m.title}</h3>
            {m.description && <p className="text-xs text-muted">{m.description}</p>}
            <div className="pt-2 flex items-center gap-3">
              {m.file_name && (
                <button
                  type="button"
                  onClick={() => handleDownload(m)}
                  className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full bg-primary text-primary-fg text-xs font-semibold"
                >
                  <FileText className="h-3.5 w-3.5" /> Download {m.file_name}
                </button>
              )}
              {m.external_url && (
                <a
                  href={m.external_url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full border border-hairline bg-subtle text-xs font-semibold hover:border-primary"
                >
                  <ExternalLink className="h-3.5 w-3.5" /> Open Link
                </a>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
