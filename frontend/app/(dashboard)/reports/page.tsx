"use client";

import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { FileDown, FileText } from "lucide-react";
import { apiFetch, downloadAuthenticated } from "@/services/api";
import type { AssessmentSummary } from "@/types";
import { Badge, Button, Card, EmptyState, Select } from "@/components/ui/primitives";

interface ReportItem {
  id: string;
  assessment_id: string;
  title: string;
  report_format: string;
  executive_summary: string;
  size_bytes: number;
  sha256: string;
  created_at: string;
}

export default function ReportsPage() {
  const qc = useQueryClient();
  const [assessmentId, setAssessmentId] = useState("");
  const [format, setFormat] = useState<"pdf" | "html" | "json" | "csv">("pdf");
  const [busy, setBusy] = useState(false);

  const { data: assessments = [] } = useQuery({
    queryKey: ["assessments"],
    queryFn: () => apiFetch<AssessmentSummary[]>("/assessments"),
  });
  const { data: reports = [] } = useQuery({
    queryKey: ["reports"],
    queryFn: () => apiFetch<ReportItem[]>("/reports"),
  });

  async function generate(e: React.FormEvent) {
    e.preventDefault();
    const targetId = assessmentId || assessments[0]?.id;
    if (!targetId) return;
    setBusy(true);
    try {
      await apiFetch("/reports", {
        method: "POST",
        body: JSON.stringify({ assessment_id: targetId, report_format: format }),
      });
      await qc.invalidateQueries({ queryKey: ["reports"] });
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight">Security Reports</h1>
        <p className="text-xs font-mono text-[#8b9bb0] mt-1">
          Generate and download verifiable PDF, HTML, JSON, and CSV penetration testing reports
        </p>
      </div>

      <Card>
        <form onSubmit={generate} className="flex flex-col sm:flex-row gap-3 items-end">
          <div className="flex-1 w-full">
            <label className="text-xs text-[#94a3b8] block mb-1">Assessment</label>
            <Select value={assessmentId || assessments[0]?.id || ""} onChange={(e) => setAssessmentId(e.target.value)}>
              {assessments.length === 0 ? (
                <option value="">No assessments available</option>
              ) : (
                assessments.map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.name} ({a.primary_target})
                  </option>
                ))
              )}
            </Select>
          </div>
          <div className="w-full sm:w-40">
            <label className="text-xs text-[#94a3b8] block mb-1">Format</label>
            <Select value={format} onChange={(e) => setFormat(e.target.value as "pdf" | "html" | "json" | "csv")}>
              <option value="pdf">PDF Report</option>
              <option value="html">HTML Report</option>
              <option value="json">JSON Export</option>
              <option value="csv">CSV Export</option>
            </Select>
          </div>
          <Button type="submit" disabled={busy || assessments.length === 0}>
            {busy ? "Generating..." : "Generate Report"}
          </Button>
        </form>
      </Card>

      <Card>
        {reports.length === 0 ? (
          <EmptyState
            icon={<FileText className="w-5 h-5" />}
            title="No reports generated yet"
            description="Select an assessment above to compile an executive and technical security report."
          />
        ) : (
          <div className="space-y-3">
            {reports.map((r) => (
              <div key={r.id} className="p-4 rounded-lg bg-[#090d12] border border-[#1b2531] flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-semibold text-white">{r.title}</span>
                    <Badge tone="emerald">{r.report_format}</Badge>
                  </div>
                  <p className="text-xs text-[#8b9bb0] mt-1 line-clamp-2">{r.executive_summary}</p>
                  <div className="text-[10px] font-mono text-[#64748b] mt-1">
                    {(r.size_bytes / 1024).toFixed(1)} KB · SHA-256: {r.sha256.slice(0, 16)}...
                  </div>
                </div>
                <Button
                  size="sm"
                  variant="secondary"
                  onClick={() => downloadAuthenticated(`/reports/${r.id}/download`, `hackergpt-report-${r.id}.${r.report_format}`)}
                >
                  <FileDown className="w-3.5 h-3.5" /> Download
                </Button>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}
