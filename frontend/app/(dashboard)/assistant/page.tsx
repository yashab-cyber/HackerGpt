"use client";

import React, { useRef, useState } from "react";
import Link from "next/link";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Bot, Plus, Send, ShieldAlert, Square, Trash2, Wrench } from "lucide-react";
import { apiFetch } from "@/services/api";
import type { AssessmentSummary } from "@/types";
import { Badge, Button, Card, Input, Select, StatusBadge } from "@/components/ui/primitives";

interface ChatMessage {
  id: string;
  role: string;
  content: string;
  metadata?: {
    mode?: string;
    llm_configured?: boolean;
    tool_cards?: Array<{
      execution_id: string;
      tool_id: string;
      target: string;
      status: string;
      duration_ms?: number | null;
      error_message?: string | null;
    }>;
    pending_approvals?: Array<{ id: string; title: string; risk_level: string }>;
  };
  created_at?: string;
}

export default function AssistantPage() {
  const qc = useQueryClient();
  const [selectedConvId, setSelectedConvId] = useState<string | null>(null);
  const [assessmentId, setAssessmentId] = useState<string>("");
  const [draft, setDraft] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const abortRef = useRef<AbortController | null>(null);

  const { data: aiStatus } = useQuery({
    queryKey: ["ai-status"],
    queryFn: () => apiFetch<{ configured: boolean; provider: string; model: string }>("/ai/status"),
  });

  const { data: assessments = [] } = useQuery({
    queryKey: ["assessments"],
    queryFn: () => apiFetch<AssessmentSummary[]>("/assessments"),
  });

  const { data: conversations = [] } = useQuery({
    queryKey: ["conversations"],
    queryFn: () =>
      apiFetch<Array<{ id: string; title: string; assessment_id: string | null; updated_at: string }>>(
        "/ai/conversations"
      ),
  });

  async function openConversation(id: string) {
    setSelectedConvId(id);
    setError("");
    const data = await apiFetch<{
      id: string;
      assessment_id: string | null;
      messages: ChatMessage[];
    }>(`/ai/conversations/${id}`);
    setMessages(data.messages);
    setAssessmentId(data.assessment_id || "");
  }

  async function deleteConversation(id: string) {
    await apiFetch(`/ai/conversations/${id}`, { method: "DELETE" });
    if (selectedConvId === id) {
      setSelectedConvId(null);
      setMessages([]);
    }
    qc.invalidateQueries({ queryKey: ["conversations"] });
  }

  async function sendMessage(e: React.FormEvent) {
    e.preventDefault();
    if (!draft.trim() || sending) return;
    const text = draft.trim();
    setDraft("");
    setError("");
    setSending(true);
    const localUser: ChatMessage = { id: `tmp-${Date.now()}`, role: "user", content: text };
    setMessages((prev) => [...prev, localUser]);
    const ctrl = new AbortController();
    abortRef.current = ctrl;

    try {
      const res = await apiFetch<{ conversation_id: string; message: ChatMessage }>("/ai/chat", {
        method: "POST",
        signal: ctrl.signal,
        body: JSON.stringify({
          conversation_id: selectedConvId || undefined,
          assessment_id: assessmentId || undefined,
          message: text,
        }),
      });
      setSelectedConvId(res.conversation_id);
      setMessages((prev) => [...prev, res.message]);
      qc.invalidateQueries({ queryKey: ["conversations"] });
    } catch (err) {
      if ((err as Error).name !== "AbortError") {
        setError(err instanceof Error ? err.message : "Failed to get assistant response.");
      }
    } finally {
      setSending(false);
      abortRef.current = null;
    }
  }

  function stopExecution() {
    abortRef.current?.abort();
    setSending(false);
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-4 gap-5 h-[calc(100vh-8rem)] min-h-[540px]">
      {/* Conversation Sidebar */}
      <Card className="lg:col-span-1 flex flex-col p-4 overflow-hidden">
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-sm font-semibold text-white">Consultations</h2>
          <Button
            size="sm"
            variant="secondary"
            onClick={() => {
              setSelectedConvId(null);
              setMessages([]);
            }}
          >
            <Plus className="w-3.5 h-3.5" /> New
          </Button>
        </div>

        <div className="mb-3">
          <label className="text-[11px] text-[#64748b] block mb-1 font-mono">Context Assessment</label>
          <Select value={assessmentId} onChange={(e) => setAssessmentId(e.target.value)}>
            <option value="">None (general guidance)</option>
            {assessments.map((a) => (
              <option key={a.id} value={a.id}>
                {a.name} — {a.primary_target}
              </option>
            ))}
          </Select>
        </div>

        <div className="flex-1 overflow-y-auto space-y-1.5">
          {conversations.length === 0 ? (
            <div className="text-xs text-[#64748b] py-6 text-center">No saved conversations yet.</div>
          ) : (
            conversations.map((c) => (
              <div
                key={c.id}
                className={`flex items-center justify-between gap-2 px-2.5 py-2 rounded-lg text-xs cursor-pointer border ${
                  selectedConvId === c.id
                    ? "bg-[#22ff88]/10 border-[#22ff88]/30 text-white"
                    : "bg-[#090d12] border-[#1a2430] text-[#94a3b8] hover:text-white"
                }`}
              >
                <button onClick={() => openConversation(c.id)} className="flex-1 text-left truncate cursor-pointer">
                  {c.title}
                </button>
                <button
                  onClick={() => deleteConversation(c.id)}
                  className="text-[#64748b] hover:text-red-400 cursor-pointer"
                  aria-label="Delete conversation"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            ))
          )}
        </div>
      </Card>

      {/* Main Chat Panel */}
      <Card className="lg:col-span-3 flex flex-col p-0 overflow-hidden">
        <div className="px-5 py-3.5 border-b border-[#1b2531] flex flex-wrap items-center justify-between gap-2 bg-[#0a0f15]">
          <div className="flex items-center gap-2.5">
            <Bot className="w-5 h-5 text-[#22ff88]" />
            <div>
              <div className="text-sm font-semibold text-white">HackerGPT AI Security Assistant</div>
              <div className="text-[11px] font-mono text-[#8b9bb0]">
                Tool executions are displayed separately from AI reasoning
              </div>
            </div>
          </div>
          {aiStatus?.configured ? (
            <Badge tone="emerald">
              LLM Ready: {aiStatus.provider} / {aiStatus.model}
            </Badge>
          ) : (
            <Link href="/integrations">
              <Badge tone="amber">LLM Unconfigured — Local Engine</Badge>
            </Link>
          )}
        </div>

        <div className="flex-1 overflow-y-auto p-5 space-y-4">
          {messages.length === 0 && (
            <div className="py-12 text-center max-w-lg mx-auto">
              <div className="w-12 h-12 mx-auto rounded-2xl bg-[#22ff88]/10 border border-[#22ff88]/30 flex items-center justify-center text-[#22ff88] mb-3">
                <Bot className="w-6 h-6" />
              </div>
              <h3 className="text-base font-semibold text-white">Context-Aware Security Guidance</h3>
              <p className="text-xs text-[#8b9bb0] mt-1">
                Link an authorized assessment on the left and ask about discovered technologies, security headers, findings, or next approved steps.
              </p>
              <div className="flex flex-wrap justify-center gap-2 mt-4">
                {[
                  "What technologies does this website use?",
                  "Summarize its security configuration.",
                  "What should happen next?",
                ].map((prompt) => (
                  <button
                    key={prompt}
                    onClick={() => setDraft(prompt)}
                    className="text-xs px-3 py-1.5 rounded-lg bg-[#0d141c] border border-[#213040] text-[#b8c7d9] hover:border-[#22ff88]/50 hover:text-white cursor-pointer"
                  >
                    {prompt}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((m) => (
            <div key={m.id} className={`flex flex-col ${m.role === "user" ? "items-end" : "items-start"}`}>
              <div
                className={`max-w-[85%] rounded-xl px-4 py-3 text-sm whitespace-pre-wrap leading-relaxed ${
                  m.role === "user"
                    ? "bg-[#22ff88]/15 border border-[#22ff88]/30 text-white"
                    : "bg-[#0d131b] border border-[#1f2b38] text-[#dce6f2]"
                }`}
              >
                {m.content}
              </div>

              {/* Separate Tool Execution Evidence Cards */}
              {m.metadata?.tool_cards && m.metadata.tool_cards.length > 0 && (
                <div className="mt-2 w-full max-w-[85%] space-y-1.5">
                  <div className="text-[10px] font-mono uppercase tracking-wider text-[#64748b] flex items-center gap-1">
                    <Wrench className="w-3 h-3" /> Actual Tool Execution Records
                  </div>
                  <div className="grid sm:grid-cols-2 gap-2">
                    {m.metadata.tool_cards.map((tc) => (
                      <div
                        key={tc.execution_id}
                        className="p-2.5 rounded-lg bg-[#080c11] border border-[#1c2836] flex items-center justify-between gap-2 text-xs"
                      >
                        <div className="min-w-0">
                          <div className="font-mono text-white truncate">{tc.tool_id}</div>
                          <div className="text-[10px] text-[#64748b] truncate font-mono">{tc.target}</div>
                        </div>
                        <StatusBadge status={tc.status} />
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Inline Approval Alerts */}
              {m.metadata?.pending_approvals && m.metadata.pending_approvals.length > 0 && (
                <div className="mt-2 w-full max-w-[85%] p-3 rounded-lg bg-amber-500/10 border border-amber-500/30 flex items-center justify-between gap-3">
                  <div className="flex items-center gap-2 text-xs text-amber-200">
                    <ShieldAlert className="w-4 h-4 shrink-0" />
                    <span>{m.metadata.pending_approvals[0].title}</span>
                  </div>
                  {assessmentId && (
                    <Link href={`/assessments/${assessmentId}`}>
                      <Button size="sm" variant="outline">Review & Approve</Button>
                    </Link>
                  )}
                </div>
              )}
            </div>
          ))}
        </div>

        {error && (
          <div className="mx-5 mb-2 text-xs text-red-300 bg-red-500/10 border border-red-500/30 rounded-lg px-3 py-2">
            {error}
          </div>
        )}

        <form onSubmit={sendMessage} className="p-4 border-t border-[#1b2531] bg-[#0a0f15] flex gap-2">
          <Input
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            placeholder="Ask about scope, assets, technologies, findings, or remediation..."
            disabled={sending}
          />
          {sending ? (
            <Button type="button" variant="danger" onClick={stopExecution}>
              <Square className="w-3.5 h-3.5" /> Stop
            </Button>
          ) : (
            <Button type="submit" disabled={!draft.trim()}>
              <Send className="w-4 h-4" /> Send
            </Button>
          )}
        </form>
      </Card>
    </div>
  );
}
