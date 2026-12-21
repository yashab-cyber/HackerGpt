"use client";

import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { KeyRound, Shield, Trash2 } from "lucide-react";
import { apiFetch } from "@/services/api";
import { useAuthStore } from "@/stores/auth-store";
import { Badge, Button, Card, Input, StatusBadge } from "@/components/ui/primitives";

export default function SettingsPage() {
  const qc = useQueryClient();
  const { user, setUser } = useAuthStore();
  const [mfaSecret, setMfaSecret] = useState("");
  const [mfaUri, setMfaUri] = useState("");
  const [mfaCode, setMfaCode] = useState("");
  const [keyName, setKeyName] = useState("");
  const [createdKey, setCreatedKey] = useState("");
  const [msg, setMsg] = useState("");

  const { data: apiKeys = [] } = useQuery({
    queryKey: ["api-keys"],
    queryFn: () => apiFetch<Array<{ id: string; name: string; key_prefix: string; is_active: boolean }>>("/auth/api-keys"),
  });

  const { data: members = [] } = useQuery({
    queryKey: ["org-members"],
    queryFn: () => apiFetch<Array<{ id: string; email: string; full_name: string; role: string; mfa_enabled: boolean }>>("/org/members"),
  });

  const { data: auditLogs = [] } = useQuery({
    queryKey: ["audit-logs"],
    queryFn: () => apiFetch<Array<{ id: string; action: string; resource_type: string; status: string; created_at: string }>>("/audit-logs"),
    enabled: user?.role === "owner" || user?.role === "admin",
  });

  async function setupMfa() {
    const res = await apiFetch<{ secret: string; otpauth_uri: string }>("/auth/mfa/setup", { method: "POST" });
    setMfaSecret(res.secret);
    setMfaUri(res.otpauth_uri);
  }

  async function enableMfa(e: React.FormEvent) {
    e.preventDefault();
    try {
      await apiFetch("/auth/mfa/enable", { method: "POST", body: JSON.stringify({ code: mfaCode }) });
      if (user) setUser({ ...user, mfa_enabled: true });
      setMfaSecret("");
      setMfaCode("");
      setMsg("MFA enabled successfully.");
    } catch (err) {
      setMsg(err instanceof Error ? err.message : "MFA activation failed.");
    }
  }

  async function createKey(e: React.FormEvent) {
    e.preventDefault();
    if (!keyName.trim()) return;
    const res = await apiFetch<{ api_key: string }>("/auth/api-keys", {
      method: "POST",
      body: JSON.stringify({ name: keyName.trim() }),
    });
    setCreatedKey(res.api_key);
    setKeyName("");
    qc.invalidateQueries({ queryKey: ["api-keys"] });
  }

  async function revokeKey(id: string) {
    await apiFetch(`/auth/api-keys/${id}`, { method: "DELETE" });
    qc.invalidateQueries({ queryKey: ["api-keys"] });
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight">Workspace Settings</h1>
        <p className="text-xs font-mono text-[#8b9bb0] mt-1">
          MFA protection, API keys, organization members, and security audit trail
        </p>
      </div>

      {msg && <div className="text-xs text-[#22ff88] font-mono">{msg}</div>}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {/* MFA */}
        <Card className="space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Shield className="w-4 h-4 text-[#22ff88]" />
              <h2 className="text-sm font-semibold text-white">Multi-Factor Authentication (TOTP)</h2>
            </div>
            <Badge tone={user?.mfa_enabled ? "emerald" : "amber"}>
              {user?.mfa_enabled ? "Enabled" : "Disabled"}
            </Badge>
          </div>
          {!user?.mfa_enabled && !mfaSecret && (
            <Button size="sm" onClick={setupMfa}>Configure TOTP Authenticator</Button>
          )}
          {mfaSecret && (
            <form onSubmit={enableMfa} className="space-y-3">
              <div className="text-xs text-[#a5b4c7]">
                Add this secret to your authenticator app:
                <div className="font-mono text-[#22ff88] bg-[#080c11] border border-[#1d2a38] p-2 rounded mt-1 break-all">{mfaSecret}</div>
                <div className="text-[10px] text-[#64748b] mt-1 break-all">{mfaUri}</div>
              </div>
              <div className="flex gap-2">
                <Input maxLength={6} placeholder="6-digit code" value={mfaCode} onChange={(e) => setMfaCode(e.target.value)} />
                <Button type="submit" size="sm">Verify & Enable</Button>
              </div>
            </form>
          )}
        </Card>

        {/* API Keys */}
        <Card className="space-y-4">
          <div className="flex items-center gap-2">
            <KeyRound className="w-4 h-4 text-[#22ff88]" />
            <h2 className="text-sm font-semibold text-white">API Keys (Hashed SHA-256)</h2>
          </div>
          <form onSubmit={createKey} className="flex gap-2">
            <Input placeholder="Key label (e.g. CI Pipeline)" value={keyName} onChange={(e) => setKeyName(e.target.value)} />
            <Button type="submit" size="sm">Create</Button>
          </form>
          {createdKey && (
            <div className="p-2.5 rounded-lg bg-emerald-500/10 border border-emerald-500/30 text-[11px] font-mono text-emerald-200 break-all">
              Copy now (shown once): {createdKey}
            </div>
          )}
          <div className="space-y-1.5">
            {apiKeys.map((k) => (
              <div key={k.id} className="flex items-center justify-between text-xs p-2 rounded bg-[#090d12] border border-[#1b2531]">
                <div>
                  <span className="text-white font-medium">{k.name}</span>{" "}
                  <span className="font-mono text-[#64748b]">{k.key_prefix}...</span>
                </div>
                {k.is_active ? (
                  <button onClick={() => revokeKey(k.id)} className="text-red-400 hover:text-red-300 cursor-pointer">
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                ) : (
                  <Badge tone="slate">revoked</Badge>
                )}
              </div>
            ))}
          </div>
        </Card>
      </div>

      <Card>
        <h2 className="text-sm font-semibold text-white mb-3">Organization Members ({members.length})</h2>
        <div className="space-y-2 text-xs">
          {members.map((m) => (
            <div key={m.id} className="flex items-center justify-between py-2 border-b border-[#18212b]">
              <div>
                <div className="text-white font-medium">{m.full_name}</div>
                <div className="font-mono text-[#64748b]">{m.email}</div>
              </div>
              <div className="flex items-center gap-2">
                {m.mfa_enabled && <Badge tone="emerald">MFA</Badge>}
                <Badge tone="blue">{m.role}</Badge>
              </div>
            </div>
          ))}
        </div>
      </Card>

      {(user?.role === "owner" || user?.role === "admin") && (
        <Card>
          <h2 className="text-sm font-semibold text-white mb-3">Recent Audit Logs</h2>
          <div className="space-y-1.5 max-h-72 overflow-y-auto text-xs font-mono">
            {auditLogs.map((lg) => (
              <div key={lg.id} className="flex items-center justify-between py-1.5 border-b border-[#18212b]">
                <span className="text-[#dce6f2]">{lg.action} <span className="text-[#64748b]">({lg.resource_type})</span></span>
                <StatusBadge status={lg.status} />
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}
