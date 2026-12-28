import React from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import {
  Award,
  Bell,
  BookOpen,
  Calendar,
  CheckCircle2,
  Compass,
  FileText,
  FolderOpen,
  GraduationCap,
  LayoutDashboard,
  LineChart,
  LogOut,
  MessageSquare,
  Moon,
  Sun,
  Timer,
  UserCircle,
  Users,
} from "lucide-react";
import { useAuth } from "../../lib/auth";
import { useTheme } from "../../hooks/useTheme";

export function AppShell({ children }: { children: React.ReactNode }) {
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();

  const navItems = [
    { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
    { to: "/academics", label: user?.role === "admin" ? "Academics & CSV" : "My Subjects", icon: BookOpen },
    { to: "/attendance", label: "Attendance", icon: CheckCircle2 },
    { to: "/assignments", label: "Homework", icon: FileText },
    { to: "/exams", label: "Exams", icon: Award },
    { to: "/materials", label: "Materials", icon: FolderOpen },
    { to: "/timetable", label: "Timetable", icon: Calendar },
    { to: "/notices", label: "Notices", icon: Bell },
    { to: "/quizzes", label: "Quizzes", icon: Timer },
    { to: "/community", label: "Doubts & Chat", icon: MessageSquare },
    { to: "/campus", label: "Leaves & Fees", icon: Compass },
    { to: "/insights", label: "Syllabus & Stats", icon: LineChart },
    ...(user?.role === "admin" ? [{ to: "/users", label: "Users & Roles", icon: Users }] : []),
    { to: "/profile", label: "Profile", icon: UserCircle },
  ];

  const handleLogout = async () => {
    await logout();
    navigate("/");
  };

  return (
    <div className="min-h-screen bg-canvas text-ink flex flex-col md:flex-row">
      {/* Desktop Sidebar */}
      <aside className="hidden md:flex md:w-64 md:flex-col border-r border-hairline bg-surface p-5 justify-between sticky top-0 h-screen">
        <div className="space-y-8">
          <Link to="/" className="flex items-center gap-2.5">
            <span className="h-9 w-9 rounded-full bg-primary text-primary-fg flex items-center justify-center">
              <GraduationCap className="h-5 w-5" />
            </span>
            <div>
              <span className="font-heading font-bold text-lg block leading-none">Gyanloop</span>
              <span className="text-xs text-muted capitalize">{user?.role} portal</span>
            </div>
          </Link>

          <nav aria-label="Primary" className="space-y-1.5">
            {navItems.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  className={({ isActive }) =>
                    `flex items-center gap-3 px-4 py-2.5 rounded-full text-sm font-medium transition-colors ${
                      isActive
                        ? "bg-primary text-primary-fg"
                        : "text-muted hover:text-ink hover:bg-subtle"
                    }`
                  }
                >
                  <Icon className="h-4 w-4" />
                  {item.label}
                </NavLink>
              );
            })}
          </nav>
        </div>

        <div className="space-y-3 pt-4 border-t border-hairline">
          <button
            onClick={toggleTheme}
            type="button"
            className="w-full flex items-center justify-between px-4 py-2 rounded-full border border-hairline text-sm hover:bg-subtle transition-colors"
          >
            <span>{theme === "dark" ? "Dark Mode" : "Light Mode"}</span>
            {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>

          <div className="px-3 py-2 rounded-card bg-subtle">
            <p className="text-sm font-semibold truncate">{user?.full_name}</p>
            <p className="text-xs text-muted truncate">{user?.email}</p>
          </div>

          <button
            onClick={handleLogout}
            type="button"
            className="w-full flex items-center justify-center gap-2 px-4 py-2 rounded-full border border-hairline text-sm font-medium hover:bg-subtle transition-colors"
          >
            <LogOut className="h-4 w-4" />
            Sign out
          </button>
        </div>
      </aside>

      {/* Mobile Header */}
      <header className="md:hidden flex items-center justify-between px-4 py-3 border-b border-hairline bg-surface sticky top-0 z-30">
        <Link to="/" className="flex items-center gap-2">
          <span className="h-8 w-8 rounded-full bg-primary text-primary-fg flex items-center justify-center">
            <GraduationCap className="h-4 w-4" />
          </span>
          <span className="font-heading font-bold text-base">Gyanloop</span>
        </Link>
        <div className="flex items-center gap-2">
          <button
            onClick={toggleTheme}
            aria-label="Toggle theme"
            type="button"
            className="p-2 rounded-full border border-hairline"
          >
            {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>
          <button
            onClick={handleLogout}
            aria-label="Sign out"
            type="button"
            className="p-2 rounded-full border border-hairline"
          >
            <LogOut className="h-4 w-4" />
          </button>
        </div>
      </header>

      {/* Main Content */}
      <main className="flex-1 p-4 md:p-8 pb-24 md:pb-8 max-w-6xl w-full mx-auto">{children}</main>

      {/* Mobile Bottom Navigation */}
      <nav
        aria-label="Mobile navigation"
        className="md:hidden fixed bottom-0 inset-x-0 bg-surface border-t border-hairline flex justify-around py-2 z-30"
      >
        {navItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                `flex flex-col items-center gap-0.5 px-3 py-1 rounded-xl text-xs font-medium ${
                  isActive ? "text-primary" : "text-muted"
                }`
              }
            >
              <Icon className="h-5 w-5" />
              <span>{item.label.split(" ")[0]}</span>
            </NavLink>
          );
        })}
      </nav>
    </div>
  );
}
