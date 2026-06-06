"use client";

import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { reportsApi } from "@/lib/api";
import { FileText, Download, ExternalLink } from "lucide-react";
import { formatDistanceToNow } from "date-fns";

export default function ReportsPage() {
  const { projectId } = useParams<{ projectId: string }>();

  const { data: reports, isLoading } = useQuery({
    queryKey: ["reports", projectId],
    queryFn: () => reportsApi.list(projectId),
  });

  return (
    <div className="p-8 max-w-4xl mx-auto">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-white">Reports</h1>
        <p className="text-slate-400 mt-1">Generated reports for this project</p>
      </div>

      {isLoading ? (
        <div className="space-y-3">
          {[1,2].map(i => <div key={i} className="h-20 bg-slate-800 rounded-xl animate-pulse" />)}
        </div>
      ) : (Array.isArray(reports) && reports.length > 0) ? (
        <div className="space-y-3">
          {reports.map((report: { id: string; title: string; format: string; created_at: string; generated_by: string | null }) => (
            <div key={report.id} className="card flex items-center gap-4">
              <div className="p-2.5 rounded-lg bg-brand-500/20 flex-shrink-0">
                <FileText className="w-5 h-5 text-brand-400" />
              </div>
              <div className="flex-1 min-w-0">
                <p className="font-medium text-white truncate">{report.title}</p>
                <p className="text-sm text-slate-400">
                  {report.format.toUpperCase()} · {formatDistanceToNow(new Date(report.created_at), { addSuffix: true })}
                </p>
              </div>
              <div className="flex items-center gap-2 flex-shrink-0">
                <a
                  href={reportsApi.view(projectId, report.id)}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="btn-secondary text-sm flex items-center gap-1.5"
                >
                  <ExternalLink className="w-4 h-4" /> View
                </a>
                <a
                  href={reportsApi.download(projectId, report.id)}
                  download
                  className="btn-primary text-sm flex items-center gap-1.5"
                >
                  <Download className="w-4 h-4" /> Download
                </a>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="card text-center py-16">
          <FileText className="w-12 h-12 text-slate-600 mx-auto mb-3" />
          <p className="text-slate-400">No reports generated yet. Complete an experiment to get reports.</p>
        </div>
      )}
    </div>
  );
}
