"use client";

import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { experimentsApi } from "@/lib/api";
import { Lightbulb, BarChart2 } from "lucide-react";

export default function ExplainabilityPage() {
  const { projectId } = useParams<{ projectId: string }>();

  const { data: experiments } = useQuery({
    queryKey: ["experiments", projectId],
    queryFn: () => experimentsApi.list(projectId),
  });

  const latestExp = experiments?.[0];
  const state = latestExp?.config as Record<string, unknown> | undefined;
  const featureImportance = state?.feature_importance as Record<string, number> | undefined;
  const limeExamples = state?.lime_examples as Array<{ instance_index: number; explanation: Array<{ feature: string; weight: number }> }> | undefined;

  const sortedFeatures = featureImportance
    ? Object.entries(featureImportance).sort((a, b) => b[1] - a[1]).slice(0, 20)
    : [];
  const maxImportance = sortedFeatures[0]?.[1] ?? 1;

  return (
    <div className="p-8 max-w-5xl mx-auto">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-white">Explainability</h1>
        <p className="text-slate-400 mt-1">SHAP and LIME explanations for the best model</p>
      </div>

      {/* SHAP Feature Importance */}
      <div className="card mb-6">
        <div className="flex items-center gap-2 mb-5">
          <BarChart2 className="w-5 h-5 text-brand-400" />
          <h2 className="text-lg font-semibold text-white">Global Feature Importance (SHAP)</h2>
        </div>

        {sortedFeatures.length > 0 ? (
          <div className="space-y-2">
            {sortedFeatures.map(([feature, value]) => (
              <div key={feature} className="flex items-center gap-3">
                <p className="text-sm text-slate-300 w-48 truncate flex-shrink-0">{feature}</p>
                <div className="flex-1 bg-slate-900 rounded-full h-2.5">
                  <div
                    className="bg-gradient-to-r from-brand-500 to-cyan-500 h-2.5 rounded-full transition-all"
                    style={{ width: `${(value / maxImportance) * 100}%` }}
                  />
                </div>
                <p className="text-sm text-slate-400 w-16 text-right flex-shrink-0">{value.toFixed(4)}</p>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-slate-400 text-sm">Feature importance will appear after the explainability agent completes.</p>
        )}
      </div>

      {/* LIME Examples */}
      {limeExamples && limeExamples.length > 0 && (
        <div className="card">
          <div className="flex items-center gap-2 mb-5">
            <Lightbulb className="w-5 h-5 text-amber-400" />
            <h2 className="text-lg font-semibold text-white">Local Explanations (LIME)</h2>
          </div>
          {limeExamples.map((ex) => (
            <div key={ex.instance_index} className="mb-6 pb-6 border-b border-slate-700 last:border-0">
              <p className="text-sm font-medium text-slate-300 mb-3">Instance #{ex.instance_index}</p>
              <div className="space-y-1.5">
                {ex.explanation.slice(0, 8).map((item) => (
                  <div key={item.feature} className="flex items-center gap-3">
                    <p className="text-xs text-slate-400 w-52 truncate">{item.feature}</p>
                    <div className="flex-1 flex items-center gap-1">
                      <div className={`h-2 rounded-full ${item.weight > 0 ? "bg-emerald-500" : "bg-red-500"}`}
                           style={{ width: `${Math.abs(item.weight) * 100}%`, minWidth: 4 }} />
                    </div>
                    <p className={`text-xs font-mono w-16 text-right ${item.weight > 0 ? "text-emerald-400" : "text-red-400"}`}>
                      {item.weight > 0 ? "+" : ""}{item.weight.toFixed(4)}
                    </p>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}

      {!featureImportance && !limeExamples && (
        <div className="card text-center py-16">
          <Lightbulb className="w-12 h-12 text-slate-600 mx-auto mb-3" />
          <p className="text-slate-400">Run an experiment to generate explainability reports.</p>
        </div>
      )}
    </div>
  );
}
