import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";
import {
  ArrowRight,
  Award,
  Bell,
  BookOpen,
  Calendar,
  CheckCircle2,
  ClipboardCheck,
  FileText,
  GraduationCap,
  HelpCircle,
  LineChart,
  MessageSquare,
  Moon,
  Search,
  ShieldCheck,
  Sparkles,
  Sun,
  Timer,
  Users,
} from "lucide-react";
import { apiFetch } from "../../lib/api";
import { useTheme } from "../../hooks/useTheme";
import { useAuth } from "../../lib/auth";

const ROTATING_PHRASES = ["Track attendance", "Submit homework", "Check results"];

const MODULE_TILES = [
  { title: "Auth & Profiles", phase: "Phase 1", icon: ShieldCheck, desc: "JWT refresh, password reset & role profiles." },
  { title: "Role Dashboards", phase: "Phase 1", icon: Sparkles, desc: "Tailored views for Admin, Teacher, Student & Parent." },
  { title: "Classes & CSV Import", phase: "Phase 1", icon: Users, desc: "Departments, courses, sections & bulk enrollment." },
  { title: "Attendance", phase: "Phase 2", icon: CheckCircle2, desc: "Edit history, 75% warning & CSV export." },
  { title: "Homework", phase: "Phase 2", icon: FileText, desc: "Deadlines, late flags, grading & resubmission." },
  { title: "Exams & Marksheet", phase: "Phase 2", icon: Award, desc: "Internal/external marks, GPA/CGPA & printable sheets." },
  { title: "Study Materials", phase: "Phase 3", icon: BookOpen, desc: "Unit-wise notes, slides & reference links." },
  { title: "Timetable", phase: "Phase 3", icon: Calendar, desc: "Weekly schedules & live substitutions." },
  { title: "Notices & Alerts", phase: "Phase 3", icon: Bell, desc: "Read tracking plus in-app & email alerts." },
  { title: "Timed Quizzes", phase: "Phase 4", icon: Timer, desc: "Question bank, countdown timer & auto-grading." },
  { title: "Doubt Forum", phase: "Phase 4", icon: HelpCircle, desc: "Peer & teacher Q&A with accepted answers." },
  { title: "Messaging & More", phase: "Phase 4", icon: MessageSquare, desc: "Direct chat, leaves, fees, feedback & analytics." },
];

const FLIP_CARDS = [
  {
    frontTitle: "75% Attendance Guardrails",
    frontTag: "Teachers & Students",
    frontDesc: "Instant subject-wise percentage tracking with full edit audit trails.",
    backDetail: "Every attendance edit logs who changed it, why, and when. Automated warnings highlight subjects below 75% before exams.",
  },
  {
    frontTitle: "Zero-Friction Homework Loop",
    frontTag: "Assignments",
    frontDesc: "Deadlines, late flags, rubric feedback, and guided resubmissions.",
    backDetail: "Students upload PDFs or docs safely; teachers grade and request resubmissions in one clean workspace.",
  },
  {
    frontTitle: "Role-Scoped Security",
    frontTag: "RBAC & Privacy",
    frontDesc: "Server-side permission checks on every endpoint and minimal personal data.",
    backDetail: "Public search never exposes student records. Teachers only see assigned sections; parents get read-only ward views.",
  },
];

interface TickerItem {
  id: string;
  title: string;
  category: string;
}

interface SearchResults {
  courses: { id: string; code: string; name: string }[];
  subjects: { id: string; code: string; name: string; credits: number }[];
  announcements: { id: string; title: string; summary: string; category: string }[];
}

export function LandingPage() {
  const { theme, toggleTheme } = useTheme();
  const { user } = useAuth();
  const [phraseIdx, setPhraseIdx] = useState(0);
  const [ticker, setTicker] = useState<TickerItem[]>([
    { id: "1", title: "Spring 2027 Semester Registration Open", category: "Academic" },
    { id: "2", title: "75% Minimum Attendance Policy Reminder", category: "Policy" },
    { id: "3", title: "Annual Tech & Innovation Symposium", category: "Campus" },
  ]);
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<SearchResults | null>(null);
  const [searching, setSearching] = useState(false);
  const [flippedIdx, setFlippedIdx] = useState<number | null>(null);

  useEffect(() => {
    const id = window.setInterval(() => {
      setPhraseIdx((prev) => (prev + 1) % ROTATING_PHRASES.length);
    }, 2600);
    return () => window.clearInterval(id);
  }, []);

  useEffect(() => {
    apiFetch<TickerItem[]>("/public/ticker")
      .then((items) => {
        if (items.length > 0) setTicker(items);
      })
      .catch(() => {
        /* keep fallback ticker when offline */
      });
  }, []);

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = query.trim();
    if (!trimmed) {
      setResults(null);
      return;
    }
    setSearching(true);
    try {
      const data = await apiFetch<SearchResults>(`/public/search?q=${encodeURIComponent(trimmed)}`);
      setResults(data);
    } catch {
      setResults({ courses: [], subjects: [], announcements: [] });
    } finally {
      setSearching(false);
    }
  };

  return (
    <div className="min-h-screen bg-canvas text-ink flex flex-col">
      {/* Announcement Ticker */}
      <div className="border-b border-hairline bg-surface overflow-hidden py-2">
        <div className="animate-ticker gap-10 items-center text-xs md:text-sm font-medium">
          {[...ticker, ...ticker].map((item, i) => (
            <div key={`${item.id}-${i}`} className="flex items-center gap-2.5 whitespace-nowrap px-4">
              <span className="px-2.5 py-0.5 rounded-full bg-accent text-accent-fg font-semibold text-xs">
                {item.category}
              </span>
              <span>{item.title}</span>
            </div>
          ))}
        </div>
      </div>

      {/* Top Navigation */}
      <header className="border-b border-hairline bg-canvas/80 backdrop-blur sticky top-0 z-30">
        <div className="max-w-6xl mx-auto px-4 md:px-6 h-16 flex items-center justify-between">
          <Link to="/" className="flex items-center gap-2.5">
            <span className="h-9 w-9 rounded-full bg-primary text-primary-fg flex items-center justify-center">
              <GraduationCap className="h-5 w-5" />
            </span>
            <span className="font-heading font-bold text-xl">Gyanloop</span>
          </Link>

          <div className="flex items-center gap-3">
            <button
              onClick={toggleTheme}
              type="button"
              aria-label="Toggle color theme"
              className="p-2.5 rounded-full border border-hairline bg-surface hover:bg-subtle transition-colors"
            >
              {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>

            {user ? (
              <Link
                to="/dashboard"
                className="px-5 py-2.5 rounded-full bg-primary text-primary-fg text-sm font-semibold hover:opacity-95 transition-opacity inline-flex items-center gap-2"
              >
                Open Portal <ArrowRight className="h-4 w-4" />
              </Link>
            ) : (
              <Link
                to="/login"
                className="px-5 py-2.5 rounded-full bg-primary text-primary-fg text-sm font-semibold hover:opacity-95 transition-opacity inline-flex items-center gap-2"
              >
                Sign in <ArrowRight className="h-4 w-4" />
              </Link>
            )}
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="max-w-6xl mx-auto px-4 md:px-6 pt-14 pb-16 text-center w-full">
        <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-accent text-accent-fg text-xs font-semibold mb-6">
          <span>Gyanloop Campus Portal</span>
          <span>•</span>
          <span>Where teaching and learning stay connected</span>
        </div>

        <h1 className="font-heading text-4xl sm:text-5xl md:text-6xl font-bold leading-tight max-w-4xl mx-auto">
          One calm workspace to{" "}
          <span className="block mt-1 text-primary min-h-[1.2em]">
            <AnimatePresence mode="wait">
              <motion.span
                key={ROTATING_PHRASES[phraseIdx]}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -10 }}
                transition={{ duration: 0.25 }}
                className="inline-block"
              >
                {ROTATING_PHRASES[phraseIdx]}
              </motion.span>
            </AnimatePresence>
          </span>
        </h1>

        <p className="mt-5 text-base md:text-lg text-muted max-w-2xl mx-auto">
          Built for colleges that value clarity: attendance, homework, marksheets, study materials, and campus notices—all in one place.
        </p>

        {/* Central Public Search Box */}
        <form onSubmit={handleSearch} className="mt-9 max-w-2xl mx-auto">
          <div className="flex items-center gap-2 p-2 rounded-full bg-surface border border-hairline shadow-sm focus-within:border-primary transition-colors">
            <Search className="h-5 w-5 text-muted ml-3 shrink-0" />
            <input
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search public courses, subjects (e.g. CS401), or campus notices..."
              aria-label="Search public college catalog"
              className="flex-1 bg-transparent px-2 py-2 text-sm md:text-base outline-none placeholder:text-muted"
            />
            <button
              type="submit"
              disabled={searching}
              className="px-5 py-2.5 rounded-full bg-primary text-primary-fg text-sm font-semibold hover:opacity-95 transition-opacity shrink-0"
            >
              {searching ? "Searching..." : "Search"}
            </button>
          </div>
          <p className="mt-2 text-xs text-muted">
            Public search shows only courses, subjects, and public notices. Personal records require login.
          </p>
        </form>

        {/* Public Search Results */}
        {results && (
          <div className="mt-6 max-w-2xl mx-auto text-left bg-surface border border-hairline rounded-card p-5 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="font-heading font-bold text-base">Public Search Results</h2>
              <button
                type="button"
                onClick={() => setResults(null)}
                className="text-xs text-muted hover:text-ink underline"
              >
                Clear
              </button>
            </div>
            {results.courses.length === 0 &&
            results.subjects.length === 0 &&
            results.announcements.length === 0 ? (
              <p className="text-sm text-muted">No public courses, subjects, or notices matched "{query}".</p>
            ) : (
              <div className="space-y-3 text-sm">
                {results.courses.map((c) => (
                  <div key={c.id} className="p-3 rounded-xl bg-subtle flex items-center justify-between">
                    <span className="font-medium">{c.name}</span>
                    <span className="text-xs px-2.5 py-0.5 rounded-full bg-surface border border-hairline">
                      Course • {c.code}
                    </span>
                  </div>
                ))}
                {results.subjects.map((s) => (
                  <div key={s.id} className="p-3 rounded-xl bg-subtle flex items-center justify-between">
                    <span className="font-medium">{s.name}</span>
                    <span className="text-xs px-2.5 py-0.5 rounded-full bg-surface border border-hairline">
                      {s.code} • {s.credits} Cr
                    </span>
                  </div>
                ))}
                {results.announcements.map((a) => (
                  <div key={a.id} className="p-3 rounded-xl bg-subtle">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-medium">{a.title}</span>
                      <span className="text-xs px-2.5 py-0.5 rounded-full bg-accent text-accent-fg font-semibold">
                        {a.category}
                      </span>
                    </div>
                    <p className="text-xs text-muted mt-1">{a.summary}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </section>

      {/* Hover-Flip Feature Cards (Tap on mobile) */}
      <section className="max-w-6xl mx-auto px-4 md:px-6 py-10 w-full">
        <div className="flex items-end justify-between mb-6">
          <div>
            <h2 className="font-heading text-2xl md:text-3xl font-bold">Designed for daily academic flow</h2>
            <p className="text-sm text-muted mt-1">Hover on desktop or tap on mobile to inspect each workflow.</p>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
          {FLIP_CARDS.map((card, idx) => {
            const isFlipped = flippedIdx === idx;
            return (
              <button
                key={card.frontTitle}
                type="button"
                onClick={() => setFlippedIdx(isFlipped ? null : idx)}
                onMouseEnter={() => setFlippedIdx(idx)}
                onMouseLeave={() => setFlippedIdx(null)}
                className="text-left group relative min-h-[210px] rounded-card border border-hairline bg-surface p-6 transition-colors hover:border-primary focus:outline-none focus:ring-2 focus:ring-primary"
              >
                {!isFlipped ? (
                  <div className="flex flex-col justify-between h-full space-y-4">
                    <span className="self-start px-3 py-1 rounded-full bg-accent text-accent-fg text-xs font-semibold">
                      {card.frontTag}
                    </span>
                    <div>
                      <h3 className="font-heading text-xl font-bold">{card.frontTitle}</h3>
                      <p className="text-sm text-muted mt-2">{card.frontDesc}</p>
                    </div>
                    <span className="text-xs font-semibold text-primary inline-flex items-center gap-1">
                      Details <ArrowRight className="h-3.5 w-3.5" />
                    </span>
                  </div>
                ) : (
                  <div className="flex flex-col justify-between h-full space-y-4">
                    <span className="self-start px-3 py-1 rounded-full bg-primary text-primary-fg text-xs font-semibold">
                      How it works
                    </span>
                    <p className="text-sm leading-relaxed">{card.backDetail}</p>
                    <span className="text-xs text-muted">Tap or move away to flip back</span>
                  </div>
                )}
              </button>
            );
          })}
        </div>
      </section>

      {/* Module Tiles */}
      <section className="max-w-6xl mx-auto px-4 md:px-6 py-12 w-full">
        <div className="mb-7">
          <h2 className="font-heading text-2xl md:text-3xl font-bold">Everything your campus needs</h2>
          <p className="text-sm text-muted mt-1">20 integrated modules rolled out cleanly across four phases.</p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {MODULE_TILES.map((mod) => {
            const Icon = mod.icon;
            return (
              <div
                key={mod.title}
                className="rounded-card border border-hairline bg-surface p-5 flex flex-col justify-between gap-3"
              >
                <div className="flex items-center justify-between">
                  <span className="h-9 w-9 rounded-full bg-subtle flex items-center justify-center text-primary">
                    <Icon className="h-4 w-4" />
                  </span>
                  <span className="text-[11px] font-semibold px-2.5 py-0.5 rounded-full bg-subtle text-muted">
                    {mod.phase}
                  </span>
                </div>
                <div>
                  <h3 className="font-heading font-bold text-base">{mod.title}</h3>
                  <p className="text-xs text-muted mt-1 leading-relaxed">{mod.desc}</p>
                </div>
              </div>
            );
          })}
        </div>
      </section>

      {/* Multi-column Footer */}
      <footer className="mt-auto border-t border-hairline bg-surface">
        <div className="max-w-6xl mx-auto px-4 md:px-6 py-12 grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-8 text-sm">
          <div className="space-y-3">
            <div className="flex items-center gap-2">
              <span className="h-8 w-8 rounded-full bg-primary text-primary-fg flex items-center justify-center">
                <GraduationCap className="h-4 w-4" />
              </span>
              <span className="font-heading font-bold text-lg">Gyanloop</span>
            </div>
            <p className="text-muted text-xs leading-relaxed">
              Where teaching and learning stay connected. Production-ready college class management portal.
            </p>
          </div>

          <div>
            <h4 className="font-heading font-bold mb-3">Portals</h4>
            <ul className="space-y-2 text-muted text-xs">
              <li><Link to="/login" className="hover:text-ink">Admin Console</Link></li>
              <li><Link to="/login" className="hover:text-ink">Teacher Workspace</Link></li>
              <li><Link to="/login" className="hover:text-ink">Student Portal</Link></li>
              <li><Link to="/login" className="hover:text-ink">Parent View</Link></li>
            </ul>
          </div>

          <div>
            <h4 className="font-heading font-bold mb-3">Core Modules</h4>
            <ul className="space-y-2 text-muted text-xs">
              <li>Attendance &amp; 75% Alerts</li>
              <li>Homework &amp; Grading</li>
              <li>Exams &amp; CGPA Marksheets</li>
              <li>Timetable &amp; Quizzes</li>
            </ul>
          </div>

          <div>
            <h4 className="font-heading font-bold mb-3">Security &amp; Access</h4>
            <ul className="space-y-2 text-muted text-xs">
              <li>Role-based Access Control</li>
              <li>Audit Logs for Marks &amp; Attendance</li>
              <li>WCAG AA Contrast &amp; Reduced Motion</li>
              <li><Link to="/forgot-password" className="hover:text-ink">Password Reset</Link></li>
            </ul>
          </div>
        </div>
        <div className="border-t border-hairline py-4 px-4 text-center text-xs text-muted">
          © {new Date().getFullYear()} Gyanloop. All rights reserved.
        </div>
      </footer>
    </div>
  );
}
