"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { FolderPlus, Plus, ShieldCheck, X } from "lucide-react";
import { apiFetch } from "@/services/api";
import type { AssessmentSummary, Project } from "@/types";
import { Button, Card, EmptyState, Input, Select, StatusBadge, Textarea } from "@/components/ui/primitives";

export default function AssessmentsPage() {
  const qc = useQueryClient();
  const [showProjectModal, setShowProjectModal] = useState(false);
  const [showAssessModal, setShowAssessModal] = useState(false);
  const [projName, setProjName] = useState("");
  const [projEnv, setProjEnv] = useState("staging");
  const [error, setError] = useState("");

  const [form, setForm] = useState({
    project_id: "",
    name: "",
    objective: "",
    primary_target: "",
    intensity: "passive",
    authorization_confirmed: false,
    authorization_statement: "",
    exclusions: "",
    allow_active_scanning: false,
    allow_local_targets: false,
  });

  const { data: projects = [] } = useQuery({
    queryKey: ["projects"],
    queryFn: () => apiFetch<Project[]>("/projects"),
  });

  const { data: assessments = [], isLoading } = useQuery({
    queryKey: ["assessments"],
    queryFn: () => apiFetch<AssessmentSummary[]>("/assessments"),
  });

  async function createProject(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    try {
      const p = await apiFetch<Project>("/projects", {
        method: "POST",
        body: JSON.stringify({ name: projName, environment: projEnv }),
      });
      setProjName("");
      setShowProjectModal(false);
      setForm((prev) => ({ ...prev, project_id: p.id }));
      qc.invalidateQueries({ queryKey: ["projects"] });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create project.");
    }
  }

  async function createAssessment(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    if (!form.authorization_confirmed) {
      setError("You must explicitly confirm target authorization before creating an assessment.");
      return;
    }
    try {
      await apiFetch("/assessments", {
        method: "POST",
        body: JSON.stringify({
          project_id: form.project_id || projects[0]?.id,
          name: form.name,
          objective: form.objective,
          primary_target: form.primary_target,
          intensity: form.intensity,
          authorization_confirmed: form.authorization_confirmed,
          authorization_statement: form.authorization_statement,
          exclusions: form.exclusions
            .split(",")
            .map((s) => s.trim())
            .filter(Boolean),
          allow_active_scanning: form.allow_active_scanning,
          allow_local_targets: form.allow_local_targets,
        }),
      });
      setShowAssessModal(false);
      setForm({
        project_id: "",
        name: "",
        objective: "",
        primary_target: "",
        intensity: "passive",
        authorization_confirmed: false,
        authorization_statement: "",
        exclusions: "",
        allow_active_scanning: false,
        allow_local_targets: false,
      });
      qc.invalidateQueries({ queryKey: ["assessments"] });
      qc.invalidateQueries({ queryKey: ["dashboard-summary"] });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create assessment.");
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-white tracking-tight">Assessments</h1>
          <p className="text-xs text-[#8b9bb0] font-mono mt-1">
            Scope-validated, authorization-gated security assessments across projects
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant="secondary" size="sm" onClick={() => setShowProjectModal(true)}>
            <FolderPlus className="w-4 h-4" /> New Project
          </Button>
          <Button
            size="sm"
            onClick={() => {
              if (projects.length === 0) {
                setShowProjectModal(true);
              } else {
                setForm((prev) => ({ ...prev, project_id: prev.project_id || projects[0].id }));
                setShowAssessModal(true);
              }
            }}
          >
            <Plus className="w-4 h-4" /> New Assessment
          </Button>
        </div>
      </div>

      {/* Projects Strip */}
      {projects.length > 0 && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          {projects.map((p) => (
            <Card key={p.id} className="p-4">
              <div className="text-sm font-semibold text-white truncate">{p.name}</div>
              <div className="text-[11px] font-mono text-[#64748b] mt-1 flex items-center justify-between">
                <span className="uppercase">{p.environment}</span>
                <span>{p.assessment_count} assessment(s)</span>
              </div>
            </Card>
          ))}
        </div>
      )}

      {/* Assessments Table */}
      <Card>
        {isLoading ? (
          <div className="py-10 text-center text-xs text-[#8b9bb0]">Loading assessments...</div>
        ) : assessments.length === 0 ? (
          <EmptyState
            icon={<ShieldCheck className="w-5 h-5" />}
            title="No assessments yet"
            description="Create a project and initialize your first explicitly authorized target assessment."
            action={
              <Button size="sm" onClick={() => (projects.length === 0 ? setShowProjectModal(true) : setShowAssessModal(true))}>
                Initialize Assessment
              </Button>
            }
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="text-[#64748b] border-b border-[#1c2633]">
                  <th className="py-2.5 pr-4">Name</th>
                  <th className="py-2.5 pr-4">Primary Target</th>
                  <th className="py-2.5 pr-4">Stage</th>
                  <th className="py-2.5 pr-4">Intensity</th>
                  <th className="py-2.5 pr-4">Assets / Findings</th>
                  <th className="py-2.5">Status</th>
                </tr>
              </thead>
              <tbody>
                {assessments.map((a) => (
                  <tr key={a.id} className="border-b border-[#141c26] hover:bg-[#0e151e]">
                    <td className="py-3 pr-4">
                      <Link href={`/assessments/${a.id}`} className="font-medium text-white hover:text-[#22ff88]">
                        {a.name}
                      </Link>
                    </td>
                    <td className="py-3 pr-4 font-mono text-[#94a3b8]">{a.primary_target}</td>
                    <td className="py-3 pr-4 font-mono text-[#8b9bb0]">{a.stage}</td>
                    <td className="py-3 pr-4 capitalize text-[#8b9bb0]">{a.intensity}</td>
                    <td className="py-3 pr-4 font-mono text-[#cbd5e1]">
                      {a.counts?.assets ?? 0} / {a.counts?.findings ?? 0}
                    </td>
                    <td className="py-3"><StatusBadge status={a.status} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {/* Project Modal */}
      {showProjectModal && (
        <div className="fixed inset-0 z-50 bg-black/75 flex items-center justify-center p-4">
          <Card className="w-full max-w-md relative">
            <button onClick={() => setShowProjectModal(false)} className="absolute right-4 top-4 text-[#64748b] hover:text-white">
              <X className="w-4 h-4" />
            </button>
            <h2 className="text-lg font-bold text-white mb-4">Create Project</h2>
            <form onSubmit={createProject} className="space-y-4">
              <div>
                <label className="text-xs text-[#94a3b8] block mb-1">Project Name</label>
                <Input required value={projName} onChange={(e) => setProjName(e.target.value)} placeholder="Customer Portal Q1" />
              </div>
              <div>
                <label className="text-xs text-[#94a3b8] block mb-1">Environment</label>
                <Select value={projEnv} onChange={(e) => setProjEnv(e.target.value)}>
                  <option value="staging">Staging</option>
                  <option value="development">Development</option>
                  <option value="lab">Authorized Lab</option>
                  <option value="production">Production (Strict Passive/Approved)</option>
                </Select>
              </div>
              {error && <div className="text-xs text-red-300">{error}</div>}
              <Button type="submit" className="w-full">Create Project</Button>
            </form>
          </Card>
        </div>
      )}

      {/* Assessment Modal */}
      {showAssessModal && (
        <div className="fixed inset-0 z-50 bg-black/75 flex items-center justify-center p-4 overflow-y-auto">
          <Card className="w-full max-w-xl relative my-8">
            <button onClick={() => setShowAssessModal(false)} className="absolute right-4 top-4 text-[#64748b] hover:text-white">
              <X className="w-4 h-4" />
            </button>
            <h2 className="text-lg font-bold text-white mb-1">Initialize Authorized Assessment</h2>
            <p className="text-xs text-[#8b9bb0] mb-4">Explicit authorization and strict scope allowlist required.</p>
            <form onSubmit={createAssessment} className="space-y-3.5">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="text-xs text-[#94a3b8] block mb-1">Project</label>
                  <Select value={form.project_id} onChange={(e) => setForm({ ...form, project_id: e.target.value })}>
                    {projects.map((p) => (
                      <option key={p.id} value={p.id}>{p.name}</option>
                    ))}
                  </Select>
                </div>
                <div>
                  <label className="text-xs text-[#94a3b8] block mb-1">Intensity</label>
                  <Select value={form.intensity} onChange={(e) => setForm({ ...form, intensity: e.target.value })}>
                    <option value="passive">Passive (DNS/HTTP/TLS)</option>
                    <option value="balanced">Balanced (Approval-Gated Active)</option>
                    <option value="thorough">Thorough (Full Approved Suite)</option>
                  </Select>
                </div>
              </div>
              <div>
                <label className="text-xs text-[#94a3b8] block mb-1">Assessment Name</label>
                <Input required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="External Web Posture Review" />
              </div>
              <div>
                <label className="text-xs text-[#94a3b8] block mb-1">Authorized Primary Target (domain, URL, IP, or CIDR /24+)</label>
                <Input required value={form.primary_target} onChange={(e) => setForm({ ...form, primary_target: e.target.value })} placeholder="example.com or https://staging.example.com" className="font-mono" />
              </div>
              <div>
                <label className="text-xs text-[#94a3b8] block mb-1">Exclusions (comma-separated)</label>
                <Input value={form.exclusions} onChange={(e) => setForm({ ...form, exclusions: e.target.value })} placeholder="admin.example.com, payments.example.com" className="font-mono" />
              </div>
              <div>
                <label className="text-xs text-[#94a3b8] block mb-1">Assessment Objective</label>
                <Textarea rows={2} value={form.objective} onChange={(e) => setForm({ ...form, objective: e.target.value })} placeholder="Evaluate TLS, security headers, exposed services, and configuration posture." />
              </div>
              <div className="p-3 rounded-lg bg-[#080d12] border border-[#223446] space-y-2.5">
                <label className="flex items-start gap-2.5 text-xs text-[#dce6f2] cursor-pointer">
                  <input
                    type="checkbox"
                    checked={form.authorization_confirmed}
                    onChange={(e) => setForm({ ...form, authorization_confirmed: e.target.checked })}
                    className="mt-0.5 accent-[#22ff88]"
                  />
                  <span>I confirm written authorization to assess this target within the defined scope.</span>
                </label>
                <Input
                  required
                  minLength={10}
                  value={form.authorization_statement}
                  onChange={(e) => setForm({ ...form, authorization_statement: e.target.value })}
                  placeholder="Reference ticket / RoE / ownership attestation (min 10 chars)"
                />
                <div className="flex flex-wrap gap-4 text-xs text-[#94a3b8]">
                  <label className="flex items-center gap-2 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={form.allow_active_scanning}
                      onChange={(e) => setForm({ ...form, allow_active_scanning: e.target.checked })}
                      className="accent-[#22ff88]"
                    />
                    Permit approval-gated active checks
                  </label>
                  <label className="flex items-center gap-2 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={form.allow_local_targets}
                      onChange={(e) => setForm({ ...form, allow_local_targets: e.target.checked })}
                      className="accent-[#22ff88]"
                    />
                    Allow local lab target (if enabled server-side)
                  </label>
                </div>
              </div>
              {error && <div className="text-xs text-red-300 bg-red-500/10 border border-red-500/30 rounded-lg px-3 py-2">{error}</div>}
              <Button type="submit" className="w-full">Create Assessment</Button>
            </form>
          </Card>
        </div>
      )}
    </div>
  );
}
