"use client";

import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { toast } from "sonner";
import { BrainCircuit, Loader2 } from "lucide-react";
import { authApi } from "@/lib/api";
import { useState } from "react";

const schema = z.object({
  email: z.string().email("Invalid email"),
  username: z.string().min(3).max(100).regex(/^[a-zA-Z0-9_-]+$/, "Only letters, numbers, hyphens and underscores"),
  full_name: z.string().optional(),
  password: z.string().min(8).refine(v => /[A-Z]/.test(v), "Must contain uppercase").refine(v => /[0-9]/.test(v), "Must contain a number"),
  confirm: z.string(),
}).refine(d => d.password === d.confirm, { message: "Passwords don't match", path: ["confirm"] });

type FormData = z.infer<typeof schema>;

export default function RegisterPage() {
  const router = useRouter();
  const [isLoading, setIsLoading] = useState(false);
  const { register, handleSubmit, formState: { errors } } = useForm<FormData>({ resolver: zodResolver(schema) });

  const onSubmit = async (data: FormData) => {
    setIsLoading(true);
    try {
      await authApi.register({ email: data.email, username: data.username, password: data.password, full_name: data.full_name });
      toast.success("Account created! Please log in.");
      router.push("/login");
    } catch {
      toast.error("Registration failed. Email or username may be taken.");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-surface-0 relative overflow-hidden">
      <div className="absolute top-1/4 left-1/4 w-96 h-96 bg-brand-600/20 rounded-full blur-3xl" />
      <div className="relative z-10 w-full max-w-md px-6">
        <div className="flex items-center justify-center gap-3 mb-8">
          <div className="p-2.5 rounded-xl bg-gradient-to-br from-brand-500 to-cyan-500">
            <BrainCircuit className="w-7 h-7 text-white" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-white leading-none">Autonomous</h1>
            <p className="text-sm text-brand-400 font-medium">Data Scientist</p>
          </div>
        </div>

        <div className="glass rounded-2xl p-8 shadow-2xl">
          <h2 className="text-xl font-semibold text-white mb-1">Create account</h2>
          <p className="text-slate-400 text-sm mb-6">Join the platform</p>

          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
            {[
              { name: "email" as const, label: "Email", type: "email", placeholder: "you@example.com" },
              { name: "username" as const, label: "Username", type: "text", placeholder: "johndoe" },
              { name: "full_name" as const, label: "Full Name (optional)", type: "text", placeholder: "John Doe" },
              { name: "password" as const, label: "Password", type: "password", placeholder: "••••••••" },
              { name: "confirm" as const, label: "Confirm Password", type: "password", placeholder: "••••••••" },
            ].map(({ name, label, type, placeholder }) => (
              <div key={name}>
                <label className="block text-sm font-medium text-slate-300 mb-1.5">{label}</label>
                <input {...register(name)} type={type} placeholder={placeholder} className="input" />
                {errors[name] && <p className="text-red-400 text-xs mt-1">{errors[name]?.message}</p>}
              </div>
            ))}
            <button type="submit" disabled={isLoading} className="btn-primary w-full flex items-center justify-center gap-2 mt-2">
              {isLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : null}
              {isLoading ? "Creating account…" : "Create account"}
            </button>
          </form>

          <div className="mt-6 pt-6 border-t border-slate-700 text-center">
            <p className="text-slate-400 text-sm">
              Already have an account?{" "}
              <a href="/login" className="text-brand-400 hover:text-brand-300 font-medium">Sign in</a>
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
