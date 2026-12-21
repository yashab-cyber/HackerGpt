"use client";

import React from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from "recharts";
import { Activity, AlertTriangle, ArrowRight, Globe2, ShieldCheck, CheckCircle2 } from "lucide-react";
import { apiFetch } from "@/services/api";
import type { DashboardSummary } from "@/types";
import { Button, Card, EmptyState, Skeleton, StatusBadge } from "@/components/ui/primitives";

const SEV_COLORS: Record<string, string> = {
  Critical: "#ef4444",
  High: "#f97316",
  Medium: "#eab308",
  Low: "#10b981",
  Info: "#38bdf8",
};

export default function DashboardPage() {
  const { data, isLoading, error } = useQuery({
    queryKey: ["dashboard-summary"],
    queryFn: () => apiFetch<DashboardSummary>("/dashboard/summary"),
    refetchInterval: 15_000,
  });

  if (isLoading) {
    return (
      <div className="space-y-6">
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map((i) => (
            <Skeleton key={i} className="h-28" />
          ))}
        </div>
        <Skeleton className="h-72" />
      </div>
    );
  }

  if (error || !data) {
    return (
      <Card className="border-red-500/30 bg-red-500/5">
        <p className="text-sm text-red-300">
          Failed to load dashboard telemetry: {error instanceof Error ? error.message : "Unknown error"}
        </p>
      </Card>
    );
  }

  const chartData = [
    { name: "Critical", count: data.vulnerabilities.critical },
    { name: "High", count: data.vulnerabilities.high },
    { name: "Medium", count: data.vulnerabilities.medium },
    { name: "Low", count: data.vulnerabilities.low },
    { name: "Info", count: data.vulnerabilities.informational },
  ];

  const kpis = [
    { label: "Total Assessments", value: data.total_assessments, icon: ShieldCheck, accent: "text-[#22ff88]" },
    { label: "Active / Pending", value: data.active_assessments, icon: Activity, accent: "text-amber-400" },
    { label: "Completed", value: data.completed_assessments, icon: CheckCircle2, accent: "text-emerald-400" },
    { label: "Discovered Assets", value: data.total_assets, icon: Globe2, accent: "text-sky-400" },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-white tracking-tight">Security Operations Overview</h1>
          <p className="text-xs text-[#8b9bb0] mt-1 font-mono">
            Live metrics aggregated from authorized assessments in your organization
          </p>
        </div>
        <div className="flex gap-2">
          <Link href="/assistant">
            <Button variant="secondary" size="sm">Open AI Assistant</Button>
          </Link>
          <Link href="/assessments">
            <Button size="sm">New Assessment</Button>
          </Link>
        </div>
      </div>

      {/* Primary KPIs */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {kpis.map(({ label, value, icon: Icon, accent }) => (
          <Card key={label} className="flex flex-col justify-between gap-3 hover:border-[#2a3b4e] transition">
            <div className="flex items-center justify-between">
              <span className="text-xs text-[#8b9bb0]">{label}</span>
              <Icon className={`w-4 h-4 ${accent}`} />
            </div>
            <div className="text-3xl font-bold font-mono text-white">{value}</div>
          </Card>
        ))}
      </div>

      {/* Severity Counts */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        {[
          { label: "Critical Findings", value: data.vulnerabilities.critical, color: "text-red-400" },
          { label: "High Findings", value: data.vulnerabilities.high, color: "text-orange-400" },
          { label: "Medium Findings", value: data.vulnerabilities.medium, color: "text-amber-300" },
          { label: "Low Findings", value: data.vulnerabilities.low, color: "text-emerald-400" },
        ].map((item) => (
          <Card key={item.label} className="p-4 flex items-center justify-between">
            <div>
              <div className="text-[11px] text-[#8b9bb0] uppercase tracking-wider font-mono">{item.label}</div>
              <div className={`text-2xl font-bold font-mono mt-1 ${item.color}`}>{item.value}</div>
            </div>
            <AlertTriangle className={`w-5 h-5 opacity-70 ${item.color}`} />
          </Card>
        ))}
      </div>

      {/* Chart + Recent Activity */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <Card className="lg:col-span-2">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm font-semibold text-white">Vulnerability Severity Distribution</h2>
            <span className="text-xs font-mono text-[#64748b]">{data.total_vulnerabilities} total</span>
          </div>
          {data.total_vulnerabilities === 0 ? (
            <EmptyState
              icon={<AlertTriangle className="w-5 h-5" />}
              title="No findings recorded yet"
              description="Run an authorized assessment and passive reconnaissance to populate live vulnerability metrics."
              action={
                <Link href="/assessments">
                  <Button size="sm">Create Assessment</Button>
                </Link>
              }
            />
          ) : (
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData} margin={{ top: 8, right: 16, left: -12, bottom: 0 }}>
                  <XAxis dataKey="name" stroke="#64748b" fontSize={12} tickLine={false} axisLine={false} />
                  <YAxis stroke="#64748b" fontSize={12} tickLine={false} axisLine={false} allowDecimals={false} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#0c1117",
                      borderColor: "#243242",
                      borderRadius: 8,
                      fontSize: 12,
                      color: "#fff",
                    }}
                  />
                  <Bar dataKey="count" radius={[6, 6, 0, 0]}>
                    {chartData.map((entry) => (
                      <Cell key={entry.name} fill={SEV_COLORS[entry.name] || "#22ff88"} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>

        <Card>
          <h2 className="text-sm font-semibold text-white mb-4">Recent Security Activity</h2>
          {data.recent_activities.length === 0 ? (
            <div className="text-xs text-[#64748b] py-8 text-center">No audit events recorded yet.</div>
          ) : (
            <div className="space-y-3">
              {data.recent_activities.map((ev) => (
                <div key={ev.id} className="flex items-start justify-between gap-2 text-xs border-b border-[#18212b] pb-2.5 last:border-0">
                  <div className="min-w-0">
                    <div className="font-mono text-[#d8e3ee] truncate">{ev.action}</div>
                    <div className="text-[11px] text-[#64748b] mt-0.5">{ev.resource_type}</div>
                  </div>
                  <StatusBadge status={ev.status} />
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>

      {/* Recent Assessments */}
      <Card>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-sm font-semibold text-white">Recent Assessments</h2>
          <Link href="/assessments" className="text-xs text-[#22ff88] hover:underline flex items-center gap-1">
            View all <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>
        {data.recent_assessments.length === 0 ? (
          <div className="text-xs text-[#64748b] py-6 text-center">
            No assessments initialized yet. Click &ldquo;New Assessment&rdquo; to begin.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="text-[#64748b] border-b border-[#1b2531]">
                  <th className="py-2.5 pr-4 font-medium">Assessment</th>
                  <th className="py-2.5 pr-4 font-medium">Target</th>
                  <th className="py-2.5 pr-4 font-medium">Stage</th>
                  <th className="py-2.5 pr-4 font-medium">Intensity</th>
                  <th className="py-2.5 font-medium">Status</th>
                </tr>
              </thead>
              <tbody>
                {data.recent_assessments.map((a) => (
                  <tr key={a.id} className="border-b border-[#141c26] hover:bg-[#0f1620]">
                    <td className="py-3 pr-4">
                      <Link href={`/assessments/${a.id}`} className="text-white font-medium hover:text-[#22ff88]">
                        {a.name}
                      </Link>
                    </td>
                    <td className="py-3 pr-4 font-mono text-[#94a3b8]">{a.primary_target}</td>
                    <td className="py-3 pr-4 font-mono text-[#8b9bb0]">{a.stage}</td>
                    <td className="py-3 pr-4 capitalize text-[#8b9bb0]">{a.intensity}</td>
                    <td className="py-3"><StatusBadge status={a.status} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}
