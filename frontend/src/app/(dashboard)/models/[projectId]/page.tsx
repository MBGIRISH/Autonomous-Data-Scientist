"use client";

import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { modelsApi, experimentsApi } from "@/lib/api";
import { Cpu, Trophy, Clock, TrendingUp } from "lucide-react";
import { clsx } from "clsx";
import type { MLModel } from "@/types";

const METRIC_LABELS: Record<string, string> = {
  accuracy: "Accuracy", f1_weighted: "F1", precision_weighted: "Precision",
  recall_weighted: "Recall", roc_auc: "ROC-AUC",
  mae: "MAE", mse: "MSE", rmse: "RMSE", r2: "R²",
};

export default function ModelDashboardPage() {
  const { projectId } = useParams<{ projectId: string }>();

  const { data: experiments } = useQuery({
    queryKey: ["experiments", projectId],
    queryFn: () => experimentsApi.list(projectId),
  });

  const latestExp = experiments?.[0];

  const { data: models, isLoading } = useQuery({
    queryKey: ["models", projectId],
    queryFn: () => modelsApi.list(projectId),
    enabled: !!projectId,
  });

  const bestModelId = latestExp?.best_model_id;

  if (isLoading) {
    return (
      <div className="p-8 max-w-6xl mx-auto">
        <div className="h-8 w-48 bg-slate-700 rounded animate-pulse mb-8" />
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {[1,2,3].map(i => <div key={i} className="h-48 bg-slate-800 rounded-xl animate-pulse" />)}
        </div>
      </div>
    );
  }

  return (
    <div className="p-8 max-w-6xl mx-auto">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-white">Model Dashboard</h1>
        <p className="text-slate-400 mt-1">Compare trained models and their performance</p>
      </div>

      {/* Best model highlight */}
      {bestModelId && models && (
        <div className="mb-6 p-5 rounded-xl bg-gradient-to-r from-brand-500/10 to-cyan-500/10 border border-brand-500/30">
          <div className="flex items-center gap-2 mb-2">
            <Trophy className="w-5 h-5 text-amber-400" />
            <span className="text-sm font-semibold text-amber-400">Best Model</span>
          </div>
          {(() => {
            const best = models.find(m => m.id === bestModelId);
            if (!best) return null;
            return (
              <div className="flex items-center gap-4 flex-wrap">
                <span className="text-white font-semibold text-lg">{best.name}</span>
                {best.test_metrics && Object.entries(best.test_metrics).map(([k, v]) => (
                  <span key={k} className="text-sm">
                    <span className="text-slate-400">{METRIC_LABELS[k] ?? k}:</span>{" "}
                    <span className="text-emerald-400 font-medium">{typeof v === "number" ? v.toFixed(4) : v}</span>
                  </span>
                ))}
              </div>
            );
          })()}
        </div>
      )}

      {/* Model cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {(models ?? []).map((model: MLModel) => (
          <div
            key={model.id}
            className={clsx(
              "card relative transition-all hover:border-brand-500/40",
              model.id === bestModelId && "border-amber-500/40"
            )}
          >
            {model.id === bestModelId && (
              <div className="absolute -top-2 -right-2">
                <span className="bg-amber-500 text-amber-950 text-xs font-bold px-2 py-0.5 rounded-full">BEST</span>
              </div>
            )}

            <div className="flex items-start justify-between mb-3">
              <div className="p-2 rounded-lg bg-brand-500/15">
                <Cpu className="w-4 h-4 text-brand-400" />
              </div>
              <span className={clsx("badge", model.status === "evaluated" ? "badge-success" : "badge-info")}>
                {model.status}
              </span>
            </div>

            <h3 className="font-semibold text-white mb-1">{model.name}</h3>
            <p className="text-sm text-slate-400 mb-4">{model.algorithm}</p>

            {model.test_metrics && (
              <div className="grid grid-cols-2 gap-2">
                {Object.entries(model.test_metrics).slice(0, 4).map(([k, v]) => (
                  <div key={k} className="bg-slate-900/60 rounded-lg p-2">
                    <p className="text-xs text-slate-500">{METRIC_LABELS[k] ?? k}</p>
                    <p className="text-sm font-semibold text-white">
                      {typeof v === "number" ? v.toFixed(4) : String(v)}
                    </p>
                  </div>
                ))}
              </div>
            )}

            {model.training_time_seconds != null && (
              <div className="mt-3 flex items-center gap-1.5 text-xs text-slate-500">
                <Clock className="w-3.5 h-3.5" />
                Trained in {model.training_time_seconds.toFixed(1)}s
              </div>
            )}
          </div>
        ))}
      </div>

      {(!models || models.length === 0) && (
        <div className="card text-center py-12">
          <Cpu className="w-12 h-12 text-slate-600 mx-auto mb-3" />
          <p className="text-slate-400">No models found. Run an experiment to train models.</p>
        </div>
      )}
    </div>
  );
}
