"use client";

import React, { useState } from "react";
import { useParams } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  CheckCircle2,
  ClipboardCheck,
  FileDown,
  Pause,
  Play,
  Radar,
  ShieldAlert,
  ShieldCheck,
  Square,
  Sparkles,
} from "lucide-react";
import { apiFetch, downloadAuthenticated } from "@/services/api";
import { useAssessmentWebSocket } from "@/hooks/use-websocket";
import type { AssessmentDetail } from "@/types";
import { Badge, Button, Card, SeverityBadge, Skeleton, StatusBadge } from "@/components/ui/primitives";

const TABS = [
  "Overview",
  "Scope",
  "Assets",
  "Reconnaissance",
  "Security Testing",
  "Vulnerabilities",
  "Evidence",
  "AI Analysis",
  "Reports",
  "Activity Logs",
] as const;

type TabName = (typeof TABS)[number];

const WORKFLOW_STAGES = [
  "initialized",
  "scope_validated",
  "reconnaissance",
  "planning",
  "awaiting_approval",
  "security_testing",
  "ai_analysis",
  "safe_validation",
  "reporting",
  "remediation_tracking",
];

export default function AssessmentWorkspacePage() {
  const { id } = useParams<{ id: string }>();
  const qc = useQueryClient();
  const [tab, setTab] = useState<TabName>("Overview");
  const [busy, setBusy] = useState("");
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const { data, isLoading } = useQuery({
    queryKey: ["assessment", id],
    queryFn: () => apiFetch<AssessmentDetail>(`/assessments/${id}`),
    refetchInterval: 12_000,
  });

  const { connected } = useAssessmentWebSocket(id, () => {
    qc.invalidateQueries({ queryKey: ["assessment", id] });
  });

  async function runAction(label: string, fn: () => Promise<unknown>) {
    setBusy(label);
    setMsg("");
    setErr("");
    try {
      await fn();
      setMsg(`${label} completed.`);
      await qc.invalidateQueries({ queryKey: ["assessment", id] });
      await qc.invalidateQueries({ queryKey: ["dashboard-summary"] });
    } catch (e) {
      setErr(e instanceof Error ? e.message : `${label} failed.`);
    } finally {
      setBusy("");
    }
  }

  async function generateReport(format: "pdf" | "html" | "json" | "csv") {
    await runAction(`Generate ${format.toUpperCase()} report`, async () => {
      const r = await apiFetch<{ id: string }>("/reports", {
        method: "POST",
        body: JSON.stringify({ assessment_id: id, report_format: format }),
      });
      await downloadAuthenticated(`/reports/${r.id}/download`, `hackergpt-report-${id}.${format}`);
    });
  }

  if (isLoading || !data) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-24" />
        <Skeleton className="h-96" />
      </div>
    );
  }

  const stageIdx = WORKFLOW_STAGES.indexOf(data.stage);
  const pendingApproval = data.approvals.find((a) => a.status === "pending");

  return (
    <div className="space-y-5">
      {/* Header & Controls */}
      <Card className="p-5">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2.5 flex-wrap">
              <h1 className="text-xl font-bold text-white">{data.name}</h1>
              <StatusBadge status={data.status} />
              <Badge tone={connected ? "emerald" : "slate"}>{connected ? "WS Live" : "Polling"}</Badge>
            </div>
            <div className="text-xs font-mono text-[#8b9bb0] mt-1">
              Target: <span className="text-white">{data.primary_target}</span> · Stage: {data.stage} · Intensity: {data.intensity}
            </div>
          </div>

          <div className="flex flex-wrap gap-2">
            <Button
              size="sm"
              variant="secondary"
              disabled={!!busy}
              onClick={() => runAction("Validate Scope", () => apiFetch(`/assessments/${id}/validate-scope`, { method: "POST" }))}
            >
              <ShieldCheck className="w-3.5 h-3.5" /> Validate Scope
            </Button>
            <Button
              size="sm"
              disabled={!!busy}
              onClick={() => runAction("Passive Recon", () => apiFetch(`/assessments/${id}/recon`, { method: "POST" }))}
            >
              <Radar className="w-3.5 h-3.5" /> Run Recon
            </Button>
            <Button
              size="sm"
              variant="secondary"
              disabled={!!busy}
              onClick={() => runAction("Generate Plan", () => apiFetch(`/assessments/${id}/plan`, { method: "POST" }))}
            >
              <ClipboardCheck className="w-3.5 h-3.5" /> Plan
            </Button>
            <Button
              size="sm"
              variant="secondary"
              disabled={!!busy}
              onClick={() => runAction("AI Analysis", () => apiFetch(`/assessments/${id}/analyze`, { method: "POST" }))}
            >
              <Sparkles className="w-3.5 h-3.5" /> Analyze
            </Button>
            <Button
              size="sm"
              variant="secondary"
              disabled={!!busy}
              onClick={() => runAction("Safe Validation", () => apiFetch(`/assessments/${id}/validate-findings`, { method: "POST" }))}
            >
              <CheckCircle2 className="w-3.5 h-3.5" /> Validate
            </Button>
            <Button
              size="sm"
              variant="ghost"
              disabled={!!busy}
              onClick={() =>
                runAction(data.status === "paused" ? "Resume" : "Pause", () =>
                  apiFetch(`/assessments/${id}/${data.status === "paused" ? "resume" : "pause"}`, { method: "POST" })
                )
              }
            >
              {data.status === "paused" ? <Play className="w-3.5 h-3.5" /> : <Pause className="w-3.5 h-3.5" />}
            </Button>
            <Button
              size="sm"
              variant="danger"
              disabled={!!busy}
              onClick={() => runAction("Emergency Stop", () => apiFetch(`/assessments/${id}/cancel`, { method: "POST" }))}
            >
              <Square className="w-3.5 h-3.5" /> Stop
            </Button>
          </div>
        </div>

        {/* Stage Stepper */}
        <div className="mt-5 flex items-center gap-1.5 overflow-x-auto pb-1">
          {WORKFLOW_STAGES.map((st, idx) => (
            <div
              key={st}
              className={`shrink-0 px-2.5 py-1 rounded text-[10px] font-mono border ${
                idx < stageIdx
                  ? "bg-emerald-500/15 border-emerald-500/30 text-emerald-300"
                  : idx === stageIdx
                  ? "bg-[#22ff88]/20 border-[#22ff88]/60 text-[#22ff88] font-bold"
                  : "bg-[#090d12] border-[#1b2531] text-[#64748b]"
              }`}
            >
              {idx + 1}. {st.replaceAll("_", " ")}
            </div>
          ))}
        </div>
      </Card>

      {/* Pending Approval Banner */}
      {pendingApproval && (
        <Card className="border-amber-500/40 bg-amber-500/10 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="flex items-start gap-3">
            <ShieldAlert className="w-5 h-5 text-amber-300 shrink-0 mt-0.5" />
            <div>
              <div className="text-sm font-semibold text-amber-100">{pendingApproval.title}</div>
              <div className="text-xs text-amber-200/80 mt-0.5">{pendingApproval.rationale}</div>
            </div>
          </div>
          <div className="flex gap-2 shrink-0">
            <Button
              size="sm"
              variant="danger"
              disabled={!!busy}
              onClick={() =>
                runAction("Reject Approval", () =>
                  apiFetch(`/assessments/${id}/approve`, {
                    method: "POST",
                    body: JSON.stringify({ approval_id: pendingApproval.id, decision: "rejected" }),
                  })
                )
              }
            >
              Reject
            </Button>
            <Button
              size="sm"
              disabled={!!busy}
              onClick={() =>
                runAction("Approve & Execute Active Checks", () =>
                  apiFetch(`/assessments/${id}/approve`, {
                    method: "POST",
                    body: JSON.stringify({ approval_id: pendingApproval.id, decision: "approved" }),
                  })
                )
              }
            >
              Approve & Execute
            </Button>
          </div>
        </Card>
      )}

      {busy && <div className="text-xs font-mono text-[#22ff88]">Executing: {busy}...</div>}
      {msg && <div className="text-xs text-emerald-300 bg-emerald-500/10 border border-emerald-500/30 rounded-lg px-3 py-2">{msg}</div>}
      {err && <div className="text-xs text-red-300 bg-red-500/10 border border-red-500/30 rounded-lg px-3 py-2">{err}</div>}

      {/* 10 Tabs */}
      <div className="flex gap-1 overflow-x-auto border-b border-[#1c2633] pb-2">
        {TABS.map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className={`px-3 py-1.5 rounded-lg text-xs whitespace-nowrap transition cursor-pointer ${
              tab === t
                ? "bg-[#22ff88]/15 text-[#22ff88] border border-[#22ff88]/30 font-medium"
                : "text-[#8b9bb0] hover:text-white"
            }`}
          >
            {t}
          </button>
        ))}
      </div>

      {/* Tab Content */}
      {tab === "Overview" && (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <Card className="p-4"><div className="text-xs text-[#8b9bb0]">Assets</div><div className="text-2xl font-mono font-bold text-white mt-1">{data.assets.length}</div></Card>
          <Card className="p-4"><div className="text-xs text-[#8b9bb0]">Technologies</div><div className="text-2xl font-mono font-bold text-sky-400 mt-1">{data.technologies.length}</div></Card>
          <Card className="p-4"><div className="text-xs text-[#8b9bb0]">Open Services</div><div className="text-2xl font-mono font-bold text-amber-300 mt-1">{data.services.length}</div></Card>
          <Card className="p-4"><div className="text-xs text-[#8b9bb0]">Findings</div><div className="text-2xl font-mono font-bold text-red-400 mt-1">{data.findings.length}</div></Card>
          <Card className="col-span-2 lg:col-span-4">
            <h3 className="text-sm font-semibold text-white mb-2">Objective & Authorization</h3>
            <p className="text-xs text-[#b8c7d9]">{data.objective || "No objective provided."}</p>
            <div className="text-xs font-mono text-[#8b9bb0] mt-3">
              Authorized: <span className="text-white">{String(data.authorization_confirmed)}</span> · Statement: {data.authorization_statement}
            </div>
          </Card>
        </div>
      )}

      {tab === "Scope" && (
        <Card className="space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-white">Authorized Scope Allowlist</h3>
            <StatusBadge status={data.scope.validated ? "verified" : "pending"} />
          </div>
          <div className="space-y-2">
            {data.scope.targets.map((t) => (
              <div key={t.id} className="p-3 rounded-lg bg-[#090d12] border border-[#1b2531] flex items-center justify-between text-xs">
                <div className="font-mono text-white">{t.target_type}: {t.value}</div>
                <StatusBadge status={t.verified ? "verified" : "pending"} />
              </div>
            ))}
          </div>
          <div className="text-xs text-[#8b9bb0] font-mono">
            Exclusions: {data.scope.exclusions.length ? data.scope.exclusions.join(", ") : "none"} · Rate Limit: {data.scope.max_requests_per_min}/min · Active Scanning: {String(data.scope.allow_active_scanning)} · Local Lab: {String(data.scope.allow_local_targets)}
          </div>
        </Card>
      )}

      {tab === "Assets" && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <Card>
            <h3 className="text-sm font-semibold text-white mb-3">Discovered Assets ({data.assets.length})</h3>
            {data.assets.length === 0 ? <p className="text-xs text-[#64748b]">Run Recon to discover assets.</p> : data.assets.map((a) => (
              <div key={a.id} className="p-2.5 border-b border-[#18212b] text-xs font-mono">
                <div className="text-white">{a.hostname} {a.status_code ? `[${a.status_code}]` : ""}</div>
                <div className="text-[#64748b]">{a.url || a.asset_type} {a.title ? `— ${a.title}` : ""}</div>
              </div>
            ))}
          </Card>
          <Card>
            <h3 className="text-sm font-semibold text-white mb-3">Technologies ({data.technologies.length}) & Services ({data.services.length})</h3>
            <div className="flex flex-wrap gap-2 mb-4">
              {data.technologies.map((t) => (
                <Badge key={t.id} tone="blue">{t.name} {t.version}</Badge>
              ))}
            </div>
            {data.services.map((s) => (
              <div key={s.id} className="text-xs font-mono text-[#cbd5e1] py-1.5 border-b border-[#18212b]">
                {s.ip_address}:{s.port}/{s.protocol} — {s.service_name} {s.product} {s.version}
              </div>
            ))}
          </Card>
        </div>
      )}

      {(tab === "Reconnaissance" || tab === "Security Testing") && (
        <Card className="space-y-3">
          <h3 className="text-sm font-semibold text-white">Tool Executions ({data.tool_executions.length})</h3>
          {data.tool_executions.length === 0 ? (
            <p className="text-xs text-[#64748b]">No tools executed yet. Run Recon or approve the active testing plan.</p>
          ) : (
            data.tool_executions.map((te) => (
              <div key={te.id} className="p-3 rounded-lg bg-[#090d12] border border-[#1b2531] space-y-2 text-xs">
                <div className="flex items-center justify-between gap-2">
                  <div className="font-mono text-white font-semibold">{te.tool_id} → {te.target}</div>
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-[#64748b]">{te.duration_ms ?? 0}ms</span>
                    <StatusBadge status={te.status} />
                  </div>
                </div>
                {te.argv_preview && <div className="font-mono text-[11px] text-[#64748b] break-all">$ {te.argv_preview}</div>}
                {te.error_message && <div className="text-red-300 font-mono text-[11px]">{te.error_message}</div>}
                {te.stdout_preview && <pre className="p-2.5 rounded bg-[#05080b] border border-[#17202b] text-[11px] text-[#b8c7d9] overflow-x-auto max-h-48">{te.stdout_preview}</pre>}
              </div>
            ))
          )}
        </Card>
      )}

      {tab === "Vulnerabilities" && (
        <Card className="space-y-3">
          <h3 className="text-sm font-semibold text-white">Findings ({data.findings.length})</h3>
          {data.findings.length === 0 ? (
            <p className="text-xs text-[#64748b]">No findings recorded yet.</p>
          ) : (
            data.findings.map((f) => (
              <div key={f.id} className="p-4 rounded-lg bg-[#090d12] border border-[#1b2531] space-y-1.5">
                <div className="flex flex-wrap items-center gap-2">
                  <SeverityBadge severity={f.severity} />
                  <span className="text-sm font-semibold text-white">{f.title}</span>
                  <StatusBadge status={f.validation_status} />
                  <span className="text-[11px] font-mono text-[#64748b] ml-auto">CVSS {f.cvss_score.toFixed(1)} · {f.cwe_id || "N/A"}</span>
                </div>
                <div className="text-xs font-mono text-[#8b9bb0]">{f.affected_endpoint || f.affected_asset} ({f.source_tool})</div>
                <p className="text-xs text-[#cbd5e1]">{f.description}</p>
                <p className="text-xs text-emerald-300/90"><strong>Remediation:</strong> {f.remediation}</p>
              </div>
            ))
          )}
        </Card>
      )}

      {tab === "Evidence" && (
        <Card className="space-y-3">
          <h3 className="text-sm font-semibold text-white">Collected Evidence ({data.evidence.length})</h3>
          {data.evidence.map((ev) => (
            <div key={ev.id} className="p-3 rounded-lg bg-[#090d12] border border-[#1b2531] text-xs space-y-1.5">
              <div className="flex items-center justify-between">
                <span className="font-semibold text-white">{ev.title}</span>
                <Badge tone="blue">{ev.evidence_type}</Badge>
              </div>
              <pre className="p-2.5 rounded bg-[#05080b] border border-[#17202b] text-[11px] text-[#b8c7d9] overflow-x-auto max-h-48">{ev.content}</pre>
              {ev.sha256 && <div className="text-[10px] font-mono text-[#64748b]">SHA-256: {ev.sha256}</div>}
            </div>
          ))}
          {data.evidence.length === 0 && <p className="text-xs text-[#64748b]">No evidence artifacts collected yet.</p>}
        </Card>
      )}

      {tab === "AI Analysis" && (
        <Card className="space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-white">AI Correlation & Agent Runs</h3>
            <Badge tone={data.analysis_summary?.llm_configured ? "emerald" : "amber"}>
              {data.analysis_summary?.mode || "not yet analyzed"}
            </Badge>
          </div>
          <div className="p-4 rounded-lg bg-[#090d12] border border-[#1b2531] text-xs text-[#dce6f2] whitespace-pre-wrap leading-relaxed">
            {data.analysis_summary?.narrative || "Click 'Analyze' above to run vulnerability correlation and executive synthesis."}
          </div>
          <div className="space-y-2">
            {data.agent_executions.map((ae) => (
              <div key={ae.id} className="p-3 rounded-lg bg-[#090d12] border border-[#1b2531] text-xs flex items-start justify-between gap-3">
                <div>
                  <div className="font-mono text-[#22ff88]">{ae.agent_key} ({ae.stage})</div>
                  <div className="text-[#b8c7d9] mt-0.5">{ae.reasoning}</div>
                </div>
                <StatusBadge status={ae.status} />
              </div>
            ))}
          </div>
        </Card>
      )}

      {tab === "Reports" && (
        <Card className="space-y-4">
          <h3 className="text-sm font-semibold text-white">Generate & Download Assessment Reports</h3>
          <p className="text-xs text-[#8b9bb0]">Reports include executive summary, asset inventory, findings, evidence, and remediation guidance.</p>
          <div className="flex flex-wrap gap-2">
            {(["pdf", "html", "json", "csv"] as const).map((fmt) => (
              <Button key={fmt} variant={fmt === "pdf" ? "primary" : "secondary"} size="sm" disabled={!!busy} onClick={() => generateReport(fmt)}>
                <FileDown className="w-3.5 h-3.5" /> Export {fmt.toUpperCase()}
              </Button>
            ))}
          </div>
        </Card>
      )}

      {tab === "Activity Logs" && (
        <Card className="space-y-2">
          <h3 className="text-sm font-semibold text-white mb-2">Assessment Audit Trail</h3>
          {data.activity_logs.map((lg) => (
            <div key={lg.id} className="py-2 border-b border-[#18212b] text-xs flex items-center justify-between gap-3 font-mono">
              <span className="text-[#dce6f2]">{lg.action}</span>
              <StatusBadge status={lg.status} />
            </div>
          ))}
          {data.activity_logs.length === 0 && <p className="text-xs text-[#64748b]">No audit logs yet.</p>}
        </Card>
      )}
    </div>
  );
}
