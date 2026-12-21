"use client";

import React from "react";
import { useQuery } from "@tanstack/react-query";
import { RefreshCw } from "lucide-react";
import { apiFetch } from "@/services/api";
import type { ToolRecord } from "@/types";
import { Badge, Button, Card, StatusBadge } from "@/components/ui/primitives";

export default function ToolsPage() {
  const { data: tools = [], isLoading, refetch, isFetching } = useQuery({
    queryKey: ["tools"],
    queryFn: () => apiFetch<ToolRecord[]>("/tools"),
  });

  async function refreshProbes() {
    await apiFetch<ToolRecord[]>("/tools?refresh=true");
    await refetch();
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-white tracking-tight">Security Tool Registry</h1>
          <p className="text-xs font-mono text-[#8b9bb0] mt-1">
            Live allowlisted tool availability probed directly from this host environment
          </p>
        </div>
        <Button size="sm" variant="secondary" disabled={isFetching} onClick={refreshProbes}>
          <RefreshCw className={`w-3.5 h-3.5 ${isFetching ? "animate-spin" : ""}`} /> Re-probe Environment
        </Button>
      </div>

      {isLoading ? (
        <div className="text-xs text-[#8b9bb0]">Probing installed tools...</div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {tools.map((t) => (
            <Card key={t.tool_id} className="flex flex-col justify-between gap-3">
              <div>
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <div className="text-sm font-semibold text-white">{t.name}</div>
                    <div className="text-[11px] font-mono text-[#64748b] mt-0.5">
                      {t.tool_id} · v{t.version}
                    </div>
                  </div>
                  <StatusBadge status={t.install_status} />
                </div>
                <p className="text-xs text-[#a5b4c7] mt-2.5 leading-relaxed">{t.description}</p>
              </div>

              <div className="space-y-2 pt-3 border-t border-[#18212b] text-[11px] font-mono">
                <div className="flex flex-wrap gap-1.5">
                  <Badge tone="blue">{t.category}</Badge>
                  <Badge tone={t.risk_level === "passive" ? "emerald" : t.risk_level === "low" ? "blue" : t.risk_level === "active" ? "amber" : "red"}>
                    {t.risk_level}
                  </Badge>
                  {t.requires_approval && <Badge tone="amber">Approval Required</Badge>}
                </div>
                <div className="text-[#64748b]">{t.status_detail}</div>
                {t.safe_defaults_note && <div className="text-emerald-300/80">Safe mode: {t.safe_defaults_note}</div>}
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
