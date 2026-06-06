import Link from "next/link";

export default function NotFound() {
  return (
    <div className="min-h-screen bg-surface-0 flex items-center justify-center">
      <div className="text-center">
        <h1 className="text-6xl font-bold text-brand-400">404</h1>
        <p className="text-slate-400 mt-4 mb-8">Page not found</p>
        <Link href="/dashboard" className="btn-primary">
          Back to Dashboard
        </Link>
      </div>
    </div>
  );
}
