"use client";

import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Bug, CheckCircle2, X } from "lucide-react";
import { apiFetch } from "@/services/api";
import type { Finding } from "@/types";
import {
  Badge,
  Button,
  Card,
  EmptyState,
  Input,
  Select,
  SeverityBadge,
  StatusBadge,
} from "@/components/ui/primitives";

export default function VulnerabilitiesPage() {
  const qc = useQueryClient();
  const [severity, setSeverity] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [search, setSearch] = useState("");
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [taskTitle, setTaskTitle] = useState("");
  const [busy, setBusy] = useState(false);

  const params = new URLSearchParams();
  if (severity) params.set("severity", severity);
  if (statusFilter) params.set("status_filter", statusFilter);
  if (search) params.set("search", search);

  const { data: findings = [], isLoading } = useQuery({
    queryKey: ["findings", severity, statusFilter, search],
    queryFn: () => apiFetch<Finding[]>(`/findings?${params.toString()}`),
  });

  const { data: detail } = useQuery({
    queryKey: ["finding-detail", selectedId],
    queryFn: () => apiFetch<Finding>(`/findings/${selectedId}`),
    enabled: !!selectedId,
  });

  async function updateStatus(findingId: string, remediationStatus: string) {
    setBusy(true);
    try {
      await apiFetch(`/findings/${findingId}`, {
        method: "PATCH",
        body: JSON.stringify({ remediation_status: remediationStatus }),
      });
      await qc.invalidateQueries({ queryKey: ["findings"] });
      await qc.invalidateQueries({ queryKey: ["finding-detail", findingId] });
    } finally {
      setBusy(false);
    }
  }

  async function validateFinding(findingId: string) {
    setBusy(true);
    try {
      await apiFetch(`/findings/${findingId}/validate`, { method: "POST" });
      await qc.invalidateQueries({ queryKey: ["findings"] });
      await qc.invalidateQueries({ queryKey: ["finding-detail", findingId] });
    } finally {
      setBusy(false);
    }
  }

  async function addTask(e: React.FormEvent) {
    e.preventDefault();
    if (!selectedId || !taskTitle.trim()) return;
    await apiFetch(`/findings/${selectedId}/remediation`, {
      method: "POST",
      body: JSON.stringify({ title: taskTitle.trim() }),
    });
    setTaskTitle("");
    qc.invalidateQueries({ queryKey: ["finding-detail", selectedId] });
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight">Vulnerability Management</h1>
        <p className="text-xs font-mono text-[#8b9bb0] mt-1">
          Prioritized findings with CWE/CVE context, evidence chains, safe validation, and remediation tracking
        </p>
      </div>

      <Card className="p-4 flex flex-col sm:flex-row gap-3">
        <Input
          placeholder="Search title or affected asset..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="sm:max-w-xs"
        />
        <Select value={severity} onChange={(e) => setSeverity(e.target.value)} className="sm:max-w-[180px]">
          <option value="">All severities</option>
          <option value="critical">Critical</option>
          <option value="high">High</option>
          <option value="medium">Medium</option>
          <option value="low">Low</option>
          <option value="informational">Informational</option>
        </Select>
        <Select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="sm:max-w-[200px]">
          <option value="">All statuses</option>
          <option value="open">Open</option>
          <option value="acknowledged">Acknowledged</option>
          <option value="fixed">Fixed</option>
          <option value="retest_required">Retest Required</option>
          <option value="accepted_risk">Accepted Risk</option>
        </Select>
      </Card>

      <Card>
        {isLoading ? (
          <div className="py-10 text-center text-xs text-[#8b9bb0]">Loading findings...</div>
        ) : findings.length === 0 ? (
          <EmptyState
            icon={<Bug className="w-5 h-5" />}
            title="No matching vulnerabilities"
            description="Adjust filters or execute an authorized assessment to discover and track real findings."
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="text-[#64748b] border-b border-[#1c2633]">
                  <th className="py-2.5 pr-4">Severity</th>
                  <th className="py-2.5 pr-4">Title</th>
                  <th className="py-2.5 pr-4">Asset</th>
                  <th className="py-2.5 pr-4">CVSS</th>
                  <th className="py-2.5 pr-4">CWE</th>
                  <th className="py-2.5 pr-4">Validation</th>
                  <th className="py-2.5">Status</th>
                </tr>
              </thead>
              <tbody>
                {findings.map((f) => (
                  <tr
                    key={f.id}
                    onClick={() => setSelectedId(f.id)}
                    className="border-b border-[#141c26] hover:bg-[#101822] cursor-pointer"
                  >
                    <td className="py-3 pr-4"><SeverityBadge severity={f.severity} /></td>
                    <td className="py-3 pr-4 font-medium text-white">{f.title}</td>
                    <td className="py-3 pr-4 font-mono text-[#94a3b8]">{f.affected_asset}</td>
                    <td className="py-3 pr-4 font-mono text-[#cbd5e1]">{f.cvss_score.toFixed(1)}</td>
                    <td className="py-3 pr-4 font-mono text-[#8b9bb0]">{f.cwe_id || "—"}</td>
                    <td className="py-3 pr-4"><StatusBadge status={f.validation_status} /></td>
                    <td className="py-3"><StatusBadge status={f.remediation_status} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {/* Finding Detail Drawer */}
      {selectedId && detail && (
        <div className="fixed inset-0 z-50 bg-black/70 flex justify-end">
          <div className="w-full max-w-2xl bg-[#0a0f15] border-l border-[#1e2a38] h-full overflow-y-auto p-6 space-y-5">
            <div className="flex items-start justify-between gap-3">
              <div>
                <div className="flex items-center gap-2 flex-wrap mb-1.5">
                  <SeverityBadge severity={detail.severity} />
                  <StatusBadge status={detail.validation_status} />
                  {detail.cwe_id && <Badge tone="purple">{detail.cwe_id}</Badge>}
                  {detail.in_cisa_kev && <Badge tone="red">CISA KEV</Badge>}
                </div>
                <h2 className="text-lg font-bold text-white">{detail.title}</h2>
                <div className="text-xs font-mono text-[#8b9bb0] mt-1">
                  {detail.affected_endpoint || detail.affected_asset} · CVSS {detail.cvss_score.toFixed(1)} · Confidence: {detail.confidence}
                </div>
              </div>
              <button onClick={() => setSelectedId(null)} className="text-[#8b9bb0] hover:text-white cursor-pointer">
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="flex flex-wrap gap-2 items-center">
              <Button size="sm" disabled={busy} onClick={() => validateFinding(detail.id)}>
                <CheckCircle2 className="w-3.5 h-3.5" /> Safe Re-Validate
              </Button>
              <Select
                className="w-44"
                value={detail.remediation_status}
                onChange={(e) => updateStatus(detail.id, e.target.value)}
              >
                <option value="open">Open</option>
                <option value="acknowledged">Acknowledged</option>
                <option value="fixed">Fixed</option>
                <option value="retest_required">Retest Required</option>
                <option value="accepted_risk">Accepted Risk</option>
              </Select>
            </div>

            <div className="space-y-3 text-xs text-[#dce6f2]">
              <div><div className="text-[#64748b] uppercase font-mono text-[10px] mb-1">Description</div>{detail.description}</div>
              <div><div className="text-[#64748b] uppercase font-mono text-[10px] mb-1">Impact</div>{detail.impact}</div>
              <div><div className="text-[#64748b] uppercase font-mono text-[10px] mb-1">Safe Reproduction</div>{detail.safe_reproduction}</div>
              <div className="p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/25">
                <div className="text-emerald-300 uppercase font-mono text-[10px] mb-1">Remediation Guidance</div>
                {detail.remediation}
              </div>
            </div>

            {detail.evidence && detail.evidence.length > 0 && (
              <div className="space-y-2">
                <div className="text-xs font-semibold text-white">Evidence</div>
                {detail.evidence.map((e) => (
                  <pre key={e.id} className="p-3 rounded-lg bg-[#05080b] border border-[#1a2430] text-[11px] text-[#b8c7d9] overflow-x-auto max-h-48">
                    {e.content}
                  </pre>
                ))}
              </div>
            )}

            <div className="space-y-2 pt-3 border-t border-[#1b2531]">
              <div className="text-xs font-semibold text-white">Remediation Tasks</div>
              {(detail.remediation_tasks || []).map((t) => (
                <div key={t.id} className="p-2.5 rounded-lg bg-[#090d12] border border-[#1b2531] text-xs flex justify-between">
                  <span className="text-white">{t.title}</span>
                  <StatusBadge status={t.status} />
                </div>
              ))}
              <form onSubmit={addTask} className="flex gap-2">
                <Input
                  placeholder="Add remediation task (e.g. Deploy CSP header)"
                  value={taskTitle}
                  onChange={(e) => setTaskTitle(e.target.value)}
                />
                <Button type="submit" size="sm" variant="secondary">Add</Button>
              </form>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
