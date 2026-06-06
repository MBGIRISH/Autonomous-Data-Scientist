"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  BrainCircuit, LayoutDashboard, Upload, BarChart3,
  Cpu, Activity, Lightbulb, FileText, MessageSquare, LogOut,
  Settings, ChevronRight
} from "lucide-react";
import { clsx } from "clsx";
import { useAuthStore } from "@/store/authStore";

const NAV_ITEMS = [
  { href: "/dashboard", icon: LayoutDashboard, label: "Dashboard" },
  { href: "/upload", icon: Upload, label: "Upload Dataset" },
  { href: "/eda", icon: BarChart3, label: "EDA Explorer" },
  { href: "/models", icon: Cpu, label: "Models" },
  { href: "/training", icon: Activity, label: "Training Monitor" },
  { href: "/explainability", icon: Lightbulb, label: "Explainability" },
  { href: "/reports", icon: FileText, label: "Reports" },
  { href: "/chat", icon: MessageSquare, label: "AI Assistant" },
];

export function Sidebar({ projectId }: { projectId?: string }) {
  const pathname = usePathname();
  const { user, logout } = useAuthStore();

  const buildHref = (base: string) =>
    projectId ? `${base}/${projectId}` : base;

  return (
    <aside className="flex flex-col h-full w-64 bg-slate-900 border-r border-slate-800">
      {/* Logo */}
      <div className="flex items-center gap-3 px-5 py-5 border-b border-slate-800">
        <div className="p-2 rounded-lg bg-gradient-to-br from-brand-500 to-cyan-500 flex-shrink-0">
          <BrainCircuit className="w-5 h-5 text-white" />
        </div>
        <div className="overflow-hidden">
          <p className="font-semibold text-white text-sm leading-none truncate">Autonomous DS</p>
          <p className="text-xs text-brand-400 mt-0.5">v1.0</p>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-3 py-4 space-y-0.5 overflow-y-auto">
        {NAV_ITEMS.map(({ href, icon: Icon, label }) => {
          const fullHref = buildHref(href);
          const isActive = pathname === fullHref || pathname.startsWith(href + "/");
          return (
            <Link
              key={href}
              href={fullHref}
              className={clsx(
                "flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all group",
                isActive
                  ? "bg-brand-500/15 text-brand-400"
                  : "text-slate-400 hover:text-slate-100 hover:bg-slate-800"
              )}
            >
              <Icon className={clsx("w-4 h-4 flex-shrink-0", isActive ? "text-brand-400" : "text-slate-500 group-hover:text-slate-300")} />
              <span className="flex-1 truncate">{label}</span>
              {isActive && <ChevronRight className="w-3.5 h-3.5 text-brand-500" />}
            </Link>
          );
        })}
      </nav>

      {/* User Footer */}
      <div className="px-3 pb-4 border-t border-slate-800 pt-3 space-y-0.5">
        <div className="flex items-center gap-3 px-3 py-2.5 rounded-lg bg-slate-800/60">
          <div className="w-7 h-7 rounded-full bg-gradient-to-br from-brand-400 to-cyan-400 flex items-center justify-center text-xs font-bold text-white flex-shrink-0">
            {user?.username?.[0]?.toUpperCase() ?? "U"}
          </div>
          <div className="overflow-hidden flex-1 min-w-0">
            <p className="text-sm font-medium text-slate-200 truncate">{user?.username}</p>
            <p className="text-xs text-slate-500 truncate">{user?.role}</p>
          </div>
        </div>
        <button
          onClick={logout}
          className="flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm text-slate-400 hover:text-red-400 hover:bg-red-500/10 transition-all w-full"
        >
          <LogOut className="w-4 h-4" />
          Sign out
        </button>
      </div>
    </aside>
  );
}
