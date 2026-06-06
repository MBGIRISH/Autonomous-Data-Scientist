"use client";

import { useEffect, useRef, useState } from "react";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { experimentsApi } from "@/lib/api";
import { CheckCircle2, XCircle, Loader2, Clock, ChevronRight } from "lucide-react";
import { clsx } from "clsx";
import type { AgentLog, Experiment, ExperimentStatus } from "@/types";

const PIPELINE_STEPS: { key: string; label: string }[] = [
  { key: "planning", label: "Planning" },
  { key: "cleaning", label: "Data Cleaning" },
  { key: "eda", label: "EDA" },
  { key: "feature_engineering", label: "Feature Engineering" },
  { key: "model_selection", label: "Model Selection" },
  { key: "training", label: "Training" },
  { key: "hyperparameter_tuning", label: "HPO (Optuna)" },
  { key: "evaluation", label: "Evaluation" },
  { key: "explainability", label: "Explainability" },
  { key: "report_generation", label: "Report Generation" },
];

const TERMINAL = new Set<ExperimentStatus>(["completed", "failed"]);

function getStepStatus(key: string, currentStatus: ExperimentStatus): "done" | "active" | "pending" | "failed" {
  if (currentStatus === "failed") return "failed";
  const order = PIPELINE_STEPS.map((s) => s.key);
  const currentIdx = order.indexOf(currentStatus);
  const stepIdx = order.indexOf(key);
  if (currentStatus === "completed") return "done";
  if (stepIdx < currentIdx) return "done";
  if (stepIdx === currentIdx) return "active";
  return "pending";
}

export default function TrainingMonitorPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const [logs, setLogs] = useState<AgentLog[]>([]);
  const logsEndRef = useRef<HTMLDivElement>(null);

  // Poll experiment status
  const { data: experiments } = useQuery({
    queryKey: ["experiments", projectId],
    queryFn: () => experimentsApi.list(projectId),
    refetchInterval: 3000,
  });

  const latestExp = experiments?.[0];

  useEffect(() => {
    if (latestExp?.agent_logs) setLogs(latestExp.agent_logs);
  }, [latestExp?.agent_logs]);

  useEffect(() => {
    logsEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [logs]);

  // WebSocket for live logs
  useEffect(() => {
    if (!latestExp?.id || TERMINAL.has(latestExp.status)) return;
    const wsUrl = `${process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8000"}/api/v1/projects/${projectId}/experiments/${latestExp.id}/ws`;
    const ws = new WebSocket(wsUrl);
    ws.onmessage = (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.type === "log") setLogs((prev) => [...prev, msg.data]);
    };
    ws.onerror = () => {};
    return () => ws.close();
  }, [latestExp?.id, latestExp?.status]);

  const status = latestExp?.status ?? "pending";

  return (
    <div className="p-8 max-w-5xl mx-auto">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-white">Training Monitor</h1>
        <p className="text-slate-400 mt-1">Live view of the autonomous pipeline</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Pipeline Steps */}
        <div className="card">
          <h2 className="text-base font-semibold text-white mb-4">Pipeline Progress</h2>
          <div className="space-y-2">
            {PIPELINE_STEPS.map(({ key, label }, idx) => {
              const stepStatus = getStepStatus(key, status as ExperimentStatus);
              return (
                <div key={key} className="flex items-center gap-3">
                  <div className={clsx("w-7 h-7 rounded-full flex items-center justify-center flex-shrink-0 text-xs font-bold",
                    stepStatus === "done" ? "bg-emerald-500/20 text-emerald-400" :
                    stepStatus === "active" ? "bg-brand-500/20 text-brand-400 ring-2 ring-brand-500" :
                    stepStatus === "failed" ? "bg-red-500/20 text-red-400" :
                    "bg-slate-700/50 text-slate-600"
                  )}>
                    {stepStatus === "done" ? <CheckCircle2 className="w-4 h-4" /> :
                     stepStatus === "active" ? <Loader2 className="w-4 h-4 animate-spin" /> :
                     stepStatus === "failed" ? <XCircle className="w-4 h-4" /> :
                     <Clock className="w-4 h-4" />}
                  </div>
                  <span className={clsx("text-sm",
                    stepStatus === "done" ? "text-slate-300" :
                    stepStatus === "active" ? "text-white font-medium" :
                    stepStatus === "failed" ? "text-red-400" :
                    "text-slate-600"
                  )}>{label}</span>
                </div>
              );
            })}
          </div>

          {/* Status badge */}
          <div className="mt-6 pt-4 border-t border-slate-700">
            <div className={clsx("flex items-center gap-2 text-sm font-medium",
              status === "completed" ? "text-emerald-400" :
              status === "failed" ? "text-red-400" : "text-brand-400"
            )}>
              {status === "completed" ? <CheckCircle2 className="w-4 h-4" /> :
               status === "failed" ? <XCircle className="w-4 h-4" /> :
               <Loader2 className="w-4 h-4 animate-spin" />}
              {status === "completed" ? "Pipeline complete" :
               status === "failed" ? "Pipeline failed" :
               `Running: ${status}`}
            </div>
          </div>
        </div>

        {/* Live Logs */}
        <div className="lg:col-span-2 card">
          <h2 className="text-base font-semibold text-white mb-4">Agent Logs</h2>
          <div className="bg-slate-950 rounded-xl p-4 h-96 overflow-y-auto font-mono text-xs space-y-1.5 border border-slate-800">
            {logs.length === 0 ? (
              <p className="text-slate-600">Waiting for pipeline to start…</p>
            ) : logs.map((log, i) => (
              <div key={i} className={clsx("flex gap-2",
                log.status === "success" ? "text-emerald-400" :
                log.status === "failed" ? "text-red-400" : "text-slate-300"
              )}>
                <span className="text-slate-600 flex-shrink-0">[{log.agent}]</span>
                <span className="text-slate-400 flex-shrink-0">{log.status === "success" ? "✓" : log.status === "failed" ? "✗" : "…"}</span>
                <span className="break-all">{log.message}</span>
              </div>
            ))}
            <div ref={logsEndRef} />
          </div>

          {status === "completed" && (
            <div className="mt-4 flex gap-3">
              <a href={`/models/${projectId}`} className="btn-primary flex-1 text-center text-sm">View Models</a>
              <a href={`/reports/${projectId}`} className="btn-secondary flex-1 text-center text-sm">View Report</a>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
