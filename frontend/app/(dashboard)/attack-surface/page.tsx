"use client";

import React from "react";
import { useQuery } from "@tanstack/react-query";
import { Globe2 } from "lucide-react";
import { apiFetch } from "@/services/api";
import { Badge, Card, EmptyState, Skeleton } from "@/components/ui/primitives";

interface SurfaceData {
  assets: Array<{ id: string; asset_type: string; hostname: string; url: string | null; status_code: number | null; title: string | null }>;
  subdomains: Array<{ id: string; hostname: string; source: string; in_scope: boolean }>;
  ips: Array<{ id: string; address: string; ip_version: number; hostname: string | null }>;
  services: Array<{ id: string; ip_address: string; port: number; protocol: string; service_name: string; product: string; version: string; state: string }>;
  technologies: Array<{ id: string; name: string; category: string; version: string; confidence: number }>;
}

export default function AttackSurfacePage() {
  const { data, isLoading } = useQuery({
    queryKey: ["attack-surface"],
    queryFn: () => apiFetch<SurfaceData>("/assets"),
  });

  if (isLoading || !data) {
    return <Skeleton className="h-96" />;
  }

  const total = data.assets.length + data.subdomains.length + data.services.length;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight">Attack Surface Inventory</h1>
        <p className="text-xs font-mono text-[#8b9bb0] mt-1">
          Consolidated assets, subdomains, IPs, exposed services, and detected technologies
        </p>
      </div>

      {total === 0 ? (
        <Card>
          <EmptyState
            icon={<Globe2 className="w-5 h-5" />}
            title="Attack surface is empty"
            description="Run passive reconnaissance inside an authorized assessment to populate live assets and fingerprints."
          />
        </Card>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          <Card>
            <h2 className="text-sm font-semibold text-white mb-3">Assets ({data.assets.length})</h2>
            <div className="space-y-2 max-h-80 overflow-y-auto">
              {data.assets.map((a) => (
                <div key={a.id} className="p-2.5 rounded-lg bg-[#090d12] border border-[#1b2531] text-xs font-mono flex items-center justify-between gap-2">
                  <div className="min-w-0">
                    <div className="text-white truncate">{a.hostname}</div>
                    <div className="text-[11px] text-[#64748b] truncate">{a.url || a.asset_type}</div>
                  </div>
                  {a.status_code && <Badge tone="emerald">{a.status_code}</Badge>}
                </div>
              ))}
            </div>
          </Card>

          <Card>
            <h2 className="text-sm font-semibold text-white mb-3">Exposed Services ({data.services.length})</h2>
            {data.services.length === 0 ? (
              <p className="text-xs text-[#64748b]">No open services recorded yet (requires approved Nmap/Masscan run).</p>
            ) : (
              <div className="space-y-2 max-h-80 overflow-y-auto">
                {data.services.map((s) => (
                  <div key={s.id} className="p-2.5 rounded-lg bg-[#090d12] border border-[#1b2531] text-xs font-mono flex items-center justify-between">
                    <span className="text-white">{s.ip_address}:{s.port}/{s.protocol}</span>
                    <span className="text-[#8b9bb0]">{s.service_name} {s.product} {s.version}</span>
                  </div>
                ))}
              </div>
            )}
          </Card>

          <Card>
            <h2 className="text-sm font-semibold text-white mb-3">IP Addresses ({data.ips.length}) & Subdomains ({data.subdomains.length})</h2>
            <div className="space-y-1.5 text-xs font-mono max-h-72 overflow-y-auto">
              {data.ips.map((ip) => (
                <div key={ip.id} className="flex justify-between py-1 border-b border-[#18212b]">
                  <span className="text-[#22ff88]">{ip.address}</span>
                  <span className="text-[#64748b]">{ip.hostname}</span>
                </div>
              ))}
              {data.subdomains.map((sd) => (
                <div key={sd.id} className="flex justify-between py-1 border-b border-[#18212b]">
                  <span className="text-white">{sd.hostname}</span>
                  <span className="text-[#64748b]">{sd.source}</span>
                </div>
              ))}
            </div>
          </Card>

          <Card>
            <h2 className="text-sm font-semibold text-white mb-3">Detected Technologies ({data.technologies.length})</h2>
            <div className="flex flex-wrap gap-2">
              {data.technologies.map((t) => (
                <Badge key={t.id} tone="blue">
                  {t.name} {t.version} ({t.confidence}%)
                </Badge>
              ))}
            </div>
          </Card>
        </div>
      )}
    </div>
  );
}
