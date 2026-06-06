"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { Plus, FolderOpen, Activity, BrainCircuit, TrendingUp } from "lucide-react";
import { projectsApi } from "@/lib/api";
import { formatDistanceToNow } from "date-fns";
import type { Project } from "@/types";

const STATUS_STYLES: Record<string, string> = {
  created: "badge-neutral",
  processing: "badge-warning",
  completed: "badge-success",
  failed: "badge-error",
};

export default function DashboardPage() {
  const { data, isLoading } = useQuery({
    queryKey: ["projects"],
    queryFn: () => projectsApi.list(),
  });

  const projects = data?.items ?? [];

  return (
    <div className="p-8 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-3xl font-bold text-white">Dashboard</h1>
          <p className="text-slate-400 mt-1">Manage your data science projects</p>
        </div>
        <Link href="/upload" className="btn-primary flex items-center gap-2">
          <Plus className="w-4 h-4" />
          New Project
        </Link>
      </div>

      {/* Stats Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        {[
          { label: "Total Projects", value: data?.total ?? 0, icon: FolderOpen, color: "text-brand-400" },
          { label: "Completed", value: projects.filter((p) => p.status === "completed").length, icon: TrendingUp, color: "text-emerald-400" },
          { label: "Processing", value: projects.filter((p) => p.status === "processing").length, icon: Activity, color: "text-amber-400" },
          { label: "Models Trained", value: "—", icon: BrainCircuit, color: "text-cyan-400" },
        ].map(({ label, value, icon: Icon, color }) => (
          <div key={label} className="card">
            <div className="flex items-center justify-between mb-3">
              <p className="text-slate-400 text-sm">{label}</p>
              <Icon className={`w-5 h-5 ${color}`} />
            </div>
            <p className={`text-3xl font-bold ${color}`}>{value}</p>
          </div>
        ))}
      </div>

      {/* Project List */}
      <div className="card">
        <h2 className="text-lg font-semibold text-white mb-4">Recent Projects</h2>
        {isLoading ? (
          <div className="space-y-3">
            {[1, 2, 3].map((i) => (
              <div key={i} className="h-16 bg-slate-700/50 rounded-lg animate-pulse" />
            ))}
          </div>
        ) : projects.length === 0 ? (
          <div className="text-center py-12">
            <FolderOpen className="w-12 h-12 text-slate-600 mx-auto mb-3" />
            <p className="text-slate-400">No projects yet</p>
            <Link href="/upload" className="btn-primary inline-flex items-center gap-2 mt-4">
              <Plus className="w-4 h-4" /> Create your first project
            </Link>
          </div>
        ) : (
          <div className="space-y-2">
            {projects.map((project: Project) => (
              <Link
                key={project.id}
                href={`/eda/${project.id}`}
                className="flex items-center justify-between p-4 rounded-lg bg-slate-900/50 hover:bg-slate-700/50 transition-colors border border-slate-800 group"
              >
                <div className="flex items-center gap-4">
                  <div className="w-9 h-9 rounded-lg bg-brand-500/20 flex items-center justify-center">
                    <FolderOpen className="w-4 h-4 text-brand-400" />
                  </div>
                  <div>
                    <p className="font-medium text-white group-hover:text-brand-300 transition-colors">{project.name}</p>
                    <p className="text-sm text-slate-500">
                      {project.problem_type ? `${project.problem_type} · ` : ""}
                      {formatDistanceToNow(new Date(project.created_at), { addSuffix: true })}
                    </p>
                  </div>
                </div>
                <span className={STATUS_STYLES[project.status] ?? "badge-neutral"}>
                  {project.status}
                </span>
              </Link>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
