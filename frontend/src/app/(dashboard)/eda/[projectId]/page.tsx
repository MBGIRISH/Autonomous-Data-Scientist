"use client";

import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { datasetsApi, experimentsApi } from "@/lib/api";
import { BarChart3, AlertTriangle, Table, TrendingUp } from "lucide-react";

export default function EDADashboardPage() {
  const { projectId } = useParams<{ projectId: string }>();

  const { data: datasets } = useQuery({
    queryKey: ["datasets", projectId],
    queryFn: () => datasetsApi.list(projectId),
  });

  const { data: experiments } = useQuery({
    queryKey: ["experiments", projectId],
    queryFn: () => experimentsApi.list(projectId),
  });

  const latestDataset = datasets?.[0];
  const latestExp = experiments?.[0];
  const edaSummary = latestExp?.config?.eda_summary as Record<string, unknown> | undefined;
  const insights = (edaSummary?.insights as string[]) ?? [];

  return (
    <div className="p-8 max-w-6xl mx-auto">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-white">EDA Dashboard</h1>
        <p className="text-slate-400 mt-1">Exploratory Data Analysis results</p>
      </div>

      {/* Dataset overview */}
      {latestDataset && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mb-6">
          {[
            { label: "Rows", value: latestDataset.num_rows?.toLocaleString() ?? "—", icon: Table },
            { label: "Columns", value: latestDataset.num_columns ?? "—", icon: Table },
            { label: "Format", value: latestDataset.file_format?.toUpperCase() ?? "—", icon: BarChart3 },
            { label: "Status", value: latestDataset.status, icon: TrendingUp },
          ].map(({ label, value, icon: Icon }) => (
            <div key={label} className="card">
              <Icon className="w-5 h-5 text-brand-400 mb-2" />
              <p className="text-2xl font-bold text-white">{value}</p>
              <p className="text-sm text-slate-400">{label}</p>
            </div>
          ))}
        </div>
      )}

      {/* Column types */}
      {latestDataset?.column_types ? (
        <div className="card mb-6">
          <h2 className="text-lg font-semibold text-white mb-4">Column Types</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-slate-400 border-b border-slate-700">
                  <th className="pb-2 pr-4">Column</th>
                  <th className="pb-2 pr-4">Type</th>
                  <th className="pb-2 pr-4">Missing</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(latestDataset.column_types).map(([col, type]) => (
                  <tr key={col} className="border-b border-slate-800 hover:bg-slate-800/30">
                    <td className="py-2 pr-4 font-mono text-slate-200">{col}</td>
                    <td className="py-2 pr-4">
                      <span className="badge badge-info">{type}</span>
                    </td>
                    <td className="py-2 pr-4 text-slate-400">
                      {latestDataset.missing_stats?.[col] ?? 0}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : null}

      {/* EDA Insights */}
      {insights.length > 0 && (
        <div className="card mb-6">
          <div className="flex items-center gap-2 mb-4">
            <AlertTriangle className="w-5 h-5 text-amber-400" />
            <h2 className="text-lg font-semibold text-white">Key Insights</h2>
          </div>
          <ul className="space-y-2">
            {insights.map((insight, i) => (
              <li key={i} className="flex items-start gap-3 text-sm text-slate-300">
                <span className="text-brand-400 font-bold mt-0.5">→</span>
                {insight}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Chart iframes */}
      {latestExp?.config?.chart_paths && Array.isArray(latestExp.config.chart_paths) && (
        <div className="card">
          <h2 className="text-lg font-semibold text-white mb-4">Visualizations</h2>
          <p className="text-slate-400 text-sm">
            {(latestExp.config.chart_paths as string[]).length} charts generated. View them via the Reports page or download the HTML report.
          </p>
          <a href={`/reports/${projectId}`} className="btn-primary inline-flex mt-4 text-sm">
            View Full Report
          </a>
        </div>
      )}

      {!latestDataset && (
        <div className="card text-center py-16">
          <BarChart3 className="w-12 h-12 text-slate-600 mx-auto mb-3" />
          <p className="text-slate-400">No dataset found. Upload a dataset to see EDA results.</p>
          <a href="/upload" className="btn-primary inline-flex mt-4 text-sm">Upload Dataset</a>
        </div>
      )}
    </div>
  );
}
