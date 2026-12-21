"use client";

import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { RefreshCw, Search } from "lucide-react";
import { apiFetch } from "@/services/api";
import { Badge, Button, Card, Input } from "@/components/ui/primitives";

interface CWEItem {
  id: string;
  name: string;
  summary: string;
  remediation: string;
  tags: string[];
}

export default function KnowledgeBasePage() {
  const [query, setQuery] = useState("");
  const [cveQuery, setCveQuery] = useState("");
  const [cveResult, setCveResult] = useState<string>("");
  const [kevStatus, setKevStatus] = useState<string>("");

  const { data: cwes = [] } = useQuery({
    queryKey: ["cwe-catalog", query],
    queryFn: () => apiFetch<CWEItem[]>(`/knowledge/cwe?q=${encodeURIComponent(query)}`),
  });

  async function lookupCve(e: React.FormEvent) {
    e.preventDefault();
    if (!cveQuery.trim()) return;
    setCveResult("Looking up CVE in local cache / NIST NVD API...");
    try {
      const res = await apiFetch<Record<string, unknown>>(`/knowledge/cve/${encodeURIComponent(cveQuery.trim())}`);
      setCveResult(JSON.stringify(res, null, 2));
    } catch (err) {
      setCveResult(err instanceof Error ? err.message : "Lookup failed.");
    }
  }

  async function syncKev() {
    setKevStatus("Syncing CISA KEV catalog...");
    try {
      const res = await apiFetch<{ ok: boolean; synced: number; error?: string; catalog_version?: string }>(
        "/knowledge/sync-kev",
        { method: "POST" }
      );
      setKevStatus(res.ok ? `Synced ${res.synced} KEV entries (catalog v${res.catalog_version}).` : res.error || "Sync failed.");
    } catch (err) {
      setKevStatus(err instanceof Error ? err.message : "Sync failed.");
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-white tracking-tight">Security Knowledge Base</h1>
          <p className="text-xs font-mono text-[#8b9bb0] mt-1">
            MITRE CWE reference library, live NIST NVD CVE lookup, and CISA KEV catalog sync
          </p>
        </div>
        <Button size="sm" variant="secondary" onClick={syncKev}>
          <RefreshCw className="w-3.5 h-3.5" /> Sync CISA KEV
        </Button>
      </div>
      {kevStatus && <div className="text-xs font-mono text-[#22ff88]">{kevStatus}</div>}

      <Card>
        <form onSubmit={lookupCve} className="flex gap-2">
          <Input
            placeholder="Lookup CVE ID via NVD (e.g. CVE-2021-44228)"
            value={cveQuery}
            onChange={(e) => setCveQuery(e.target.value)}
            className="font-mono"
          />
          <Button type="submit" size="sm">
            <Search className="w-3.5 h-3.5" /> Lookup
          </Button>
        </form>
        {cveResult && (
          <pre className="mt-3 p-3 rounded-lg bg-[#05080b] border border-[#1b2531] text-xs text-[#b8c7d9] overflow-x-auto max-h-60">
            {cveResult}
          </pre>
        )}
      </Card>

      <div className="space-y-3">
        <Input
          placeholder="Filter MITRE CWE catalog (e.g. TLS, headers, cookie, SSRF)..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {cwes.map((c) => (
            <Card key={c.id} className="space-y-2">
              <div className="flex items-center gap-2">
                <Badge tone="purple">{c.id}</Badge>
                <span className="text-sm font-semibold text-white">{c.name}</span>
              </div>
              <p className="text-xs text-[#a5b4c7]">{c.summary}</p>
              <p className="text-xs text-emerald-300/90"><strong>Remediation:</strong> {c.remediation}</p>
            </Card>
          ))}
        </div>
      </div>
    </div>
  );
}
