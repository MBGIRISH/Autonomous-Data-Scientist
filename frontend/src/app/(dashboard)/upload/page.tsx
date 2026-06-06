"use client";

import { useState, useCallback } from "react";
import { useRouter } from "next/navigation";
import { useDropzone } from "react-dropzone";
import { useMutation } from "@tanstack/react-query";
import { toast } from "sonner";
import { Upload, FileText, Loader2, CheckCircle2, X, BrainCircuit } from "lucide-react";
import { projectsApi, datasetsApi, experimentsApi } from "@/lib/api";
import { clsx } from "clsx";

export default function UploadPage() {
  const router = useRouter();
  const [file, setFile] = useState<File | null>(null);
  const [projectName, setProjectName] = useState("");
  const [targetColumn, setTargetColumn] = useState("");
  const [description, setDescription] = useState("");
  const [step, setStep] = useState<"upload" | "configure" | "running">("upload");

  const onDrop = useCallback((accepted: File[]) => {
    if (accepted[0]) setFile(accepted[0]);
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { "text/csv": [".csv"], "application/octet-stream": [".parquet"], "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": [".xlsx"] },
    maxFiles: 1,
    maxSize: 500 * 1024 * 1024,
  });

  const runPipeline = useMutation({
    mutationFn: async () => {
      // 1. Create project
      const project = await projectsApi.create({ name: projectName, description });
      // 2. Upload dataset
      const upload = await datasetsApi.upload(project.id, file!);
      // 3. Create experiment (triggers pipeline)
      const experiment = await experimentsApi.create(project.id, {
        name: `Experiment — ${new Date().toLocaleDateString()}`,
        dataset_id: upload.dataset_id,
        target_column: targetColumn,
      });
      return { project, experiment };
    },
    onSuccess: ({ project }) => {
      toast.success("Pipeline started! Redirecting to training monitor…");
      setTimeout(() => router.push(`/training/${project.id}`), 1500);
    },
    onError: () => toast.error("Failed to start pipeline. Please try again."),
  });

  const formatBytes = (bytes: number) => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  return (
    <div className="p-8 max-w-3xl mx-auto">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-white">New Project</h1>
        <p className="text-slate-400 mt-1">Upload your dataset and launch the autonomous pipeline</p>
      </div>

      {/* Step 1: Upload */}
      <div className="card mb-6">
        <h2 className="text-lg font-semibold text-white mb-4">1. Upload Dataset</h2>

        {!file ? (
          <div
            {...getRootProps()}
            className={clsx(
              "border-2 border-dashed rounded-xl p-10 text-center cursor-pointer transition-all",
              isDragActive ? "border-brand-400 bg-brand-500/10" : "border-slate-600 hover:border-slate-500 hover:bg-slate-800/30"
            )}
          >
            <input {...getInputProps()} />
            <Upload className="w-12 h-12 text-slate-500 mx-auto mb-3" />
            <p className="text-slate-300 font-medium">
              {isDragActive ? "Drop it here!" : "Drag & drop your dataset"}
            </p>
            <p className="text-slate-500 text-sm mt-1">CSV, Parquet, or XLSX — up to 500 MB</p>
            <button className="btn-secondary mt-4 text-sm">Browse files</button>
          </div>
        ) : (
          <div className="flex items-center gap-4 p-4 bg-slate-900/50 rounded-xl border border-slate-700">
            <div className="p-2.5 rounded-lg bg-emerald-500/20">
              <FileText className="w-5 h-5 text-emerald-400" />
            </div>
            <div className="flex-1 min-w-0">
              <p className="font-medium text-white truncate">{file.name}</p>
              <p className="text-sm text-slate-400">{formatBytes(file.size)}</p>
            </div>
            <button onClick={() => setFile(null)} className="p-1.5 hover:bg-slate-700 rounded-lg transition-colors">
              <X className="w-4 h-4 text-slate-400" />
            </button>
          </div>
        )}
      </div>

      {/* Step 2: Configure */}
      <div className="card mb-6">
        <h2 className="text-lg font-semibold text-white mb-4">2. Configure Project</h2>
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-slate-300 mb-1.5">Project Name *</label>
            <input className="input" placeholder="e.g., Customer Churn Analysis" value={projectName} onChange={(e) => setProjectName(e.target.value)} />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-300 mb-1.5">Target Column *</label>
            <input className="input" placeholder="e.g., churn, price, cluster" value={targetColumn} onChange={(e) => setTargetColumn(e.target.value)} />
            <p className="text-slate-500 text-xs mt-1">The column the model should predict. Leave empty for clustering.</p>
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-300 mb-1.5">Description (optional)</label>
            <textarea className="input resize-none h-20" placeholder="Describe the dataset and objective…" value={description} onChange={(e) => setDescription(e.target.value)} />
          </div>
        </div>
      </div>

      {/* Launch Button */}
      <button
        onClick={() => runPipeline.mutate()}
        disabled={!file || !projectName || runPipeline.isPending}
        className="btn-primary w-full flex items-center justify-center gap-2 py-3 text-base"
      >
        {runPipeline.isPending ? (
          <><Loader2 className="w-5 h-5 animate-spin" /> Launching pipeline…</>
        ) : (
          <><BrainCircuit className="w-5 h-5" /> Launch Autonomous Pipeline</>
        )}
      </button>

      <p className="text-center text-slate-500 text-xs mt-4">
        The system will automatically clean, analyse, engineer features, train models, and generate a report.
      </p>
    </div>
  );
}
