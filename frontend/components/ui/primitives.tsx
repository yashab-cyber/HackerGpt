import React from "react";
import { clsx } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: Array<string | undefined | null | false>) {
  return twMerge(clsx(inputs));
}

export function Card({ className, ...props }: React.HTMLAttributes<HTMLDivElement>) {
  return <div className={cn("panel p-5", className)} {...props} />;
}

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "secondary" | "danger" | "ghost" | "outline";
  size?: "sm" | "md" | "lg";
}

export function Button({ className, variant = "primary", size = "md", ...props }: ButtonProps) {
  const variants = {
    primary: "bg-[#22ff88] text-[#05090a] hover:bg-[#3eff99] font-semibold accent-glow disabled:opacity-50",
    secondary: "bg-[#151e29] text-[#e5edf5] border border-[#243242] hover:bg-[#1b2735] disabled:opacity-50",
    outline: "bg-transparent text-[#d0dce8] border border-[#28384a] hover:border-[#22ff88]/50 hover:text-white",
    danger: "bg-red-500/15 text-red-300 border border-red-500/40 hover:bg-red-500/25 disabled:opacity-50",
    ghost: "bg-transparent text-[#94a3b8] hover:text-white hover:bg-[#151e29]",
  };
  const sizes = {
    sm: "px-3 py-1.5 text-xs rounded-lg gap-1.5",
    md: "px-4 py-2 text-sm rounded-lg gap-2",
    lg: "px-5 py-2.5 text-sm rounded-xl gap-2",
  };
  return (
    <button
      className={cn(
        "inline-flex items-center justify-center transition-all cursor-pointer disabled:cursor-not-allowed whitespace-nowrap",
        variants[variant],
        sizes[size],
        className
      )}
      {...props}
    />
  );
}

export function Input({ className, ...props }: React.InputHTMLAttributes<HTMLInputElement>) {
  return (
    <input
      className={cn(
        "w-full rounded-lg bg-[#080c11] border border-[#1f2b38] px-3 py-2 text-sm text-[#eef2f6] placeholder-[#56677c] focus:outline-none focus:border-[#22ff88]/60 focus:ring-1 focus:ring-[#22ff88]/30 transition",
        className
      )}
      {...props}
    />
  );
}

export function Textarea({ className, ...props }: React.TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return (
    <textarea
      className={cn(
        "w-full rounded-lg bg-[#080c11] border border-[#1f2b38] px-3 py-2 text-sm text-[#eef2f6] placeholder-[#56677c] focus:outline-none focus:border-[#22ff88]/60 focus:ring-1 focus:ring-[#22ff88]/30 transition",
        className
      )}
      {...props}
    />
  );
}

export function Select({ className, ...props }: React.SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <select
      className={cn(
        "w-full rounded-lg bg-[#080c11] border border-[#1f2b38] px-3 py-2 text-sm text-[#eef2f6] focus:outline-none focus:border-[#22ff88]/60 transition",
        className
      )}
      {...props}
    />
  );
}

export function Badge({
  children,
  className,
  tone = "slate",
}: {
  children: React.ReactNode;
  className?: string;
  tone?: "emerald" | "red" | "orange" | "amber" | "blue" | "slate" | "purple";
}) {
  const tones = {
    emerald: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
    red: "bg-red-500/15 text-red-300 border-red-500/30",
    orange: "bg-orange-500/15 text-orange-300 border-orange-500/30",
    amber: "bg-amber-500/15 text-amber-300 border-amber-500/30",
    blue: "bg-sky-500/15 text-sky-300 border-sky-500/30",
    purple: "bg-purple-500/15 text-purple-300 border-purple-500/30",
    slate: "bg-slate-500/15 text-slate-300 border-slate-500/30",
  };
  return (
    <span
      className={cn(
        "inline-flex items-center px-2 py-0.5 text-[11px] font-medium uppercase tracking-wide rounded-full border font-mono",
        tones[tone],
        className
      )}
    >
      {children}
    </span>
  );
}

export function SeverityBadge({ severity }: { severity: string }) {
  const s = (severity || "informational").toLowerCase();
  const tone =
    s === "critical" ? "red" : s === "high" ? "orange" : s === "medium" ? "amber" : s === "low" ? "emerald" : "blue";
  return <Badge tone={tone}>{s}</Badge>;
}

export function StatusBadge({ status }: { status: string }) {
  const s = (status || "unknown").toLowerCase();
  const tone =
    ["completed", "available", "confirmed", "fixed", "approved", "verified", "configured"].includes(s)
      ? "emerald"
      : ["running", "queued", "in_progress", "configured_via_env"].includes(s)
      ? "blue"
      : ["awaiting_approval", "pending", "potential", "manual_review_required", "retest_required", "paused"].includes(s)
      ? "amber"
      : ["failed", "blocked", "rejected", "cancelled", "interrupted", "timed_out", "false_positive"].includes(s)
      ? "red"
      : "slate";
  return <Badge tone={tone}>{s.replaceAll("_", " ")}</Badge>;
}

export function Skeleton({ className }: { className?: string }) {
  return <div className={cn("animate-pulse rounded-lg bg-[#141d27]", className)} />;
}

export function EmptyState({
  icon,
  title,
  description,
  action,
}: {
  icon: React.ReactNode;
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="flex flex-col items-center justify-center text-center py-12 px-6 border border-dashed border-[#213040] rounded-xl bg-[#090d12]">
      <div className="w-11 h-11 rounded-xl bg-[#111923] border border-[#223244] flex items-center justify-center text-[#22ff88] mb-3">
        {icon}
      </div>
      <h3 className="text-sm font-semibold text-white">{title}</h3>
      <p className="text-xs text-[#8b9bb0] max-w-md mt-1 mb-4">{description}</p>
      {action}
    </div>
  );
}
