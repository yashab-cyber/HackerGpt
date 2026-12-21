"use client";

import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { apiFetch } from "@/services/api";
import { Button, Card, Input, StatusBadge } from "@/components/ui/primitives";

interface IntegrationItem {
  provider: string;
  display_name: string;
  enabled: boolean;
  status: string;
  has_secret: boolean;
  public_settings: Record<string, string>;
}

export default function IntegrationsPage() {
  const qc = useQueryClient();
  const [editing, setEditing] = useState<string | null>(null);
  const [apiKey, setApiKey] = useState("");
  const [model, setModel] = useState("");
  const [baseUrl, setBaseUrl] = useState("");
  const [feedback, setFeedback] = useState<Record<string, string>>({});

  const { data: items = [] } = useQuery({
    queryKey: ["integrations"],
    queryFn: () => apiFetch<IntegrationItem[]>("/integrations"),
  });

  async function save(provider: string) {
    try {
      await apiFetch(`/integrations/${provider}`, {
        method: "PUT",
        body: JSON.stringify({
          enabled: true,
          public_settings: {
            ...(model ? { model } : {}),
            ...(baseUrl ? { base_url: baseUrl } : {}),
          },
          secrets: apiKey ? { api_key: apiKey } : {},
        }),
      });
      setApiKey("");
      setEditing(null);
      setFeedback((p) => ({ ...p, [provider]: "Encrypted configuration saved." }));
      await qc.invalidateQueries({ queryKey: ["integrations"] });
      await qc.invalidateQueries({ queryKey: ["ai-status"] });
    } catch (err) {
      setFeedback((p) => ({ ...p, [provider]: err instanceof Error ? err.message : "Save failed." }));
    }
  }

  async function test(provider: string) {
    try {
      const res = await apiFetch<{ ok: boolean; detail: string }>(`/integrations/${provider}/test`, {
        method: "POST",
      });
      setFeedback((p) => ({ ...p, [provider]: res.detail }));
    } catch (err) {
      setFeedback((p) => ({ ...p, [provider]: err instanceof Error ? err.message : "Test failed." }));
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight">Integrations</h1>
        <p className="text-xs font-mono text-[#8b9bb0] mt-1">
          Secrets are encrypted at rest using Fernet and never returned to the browser
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {items.map((item) => (
          <Card key={item.provider} className="space-y-3">
            <div className="flex items-start justify-between gap-2">
              <div>
                <div className="text-sm font-semibold text-white">{item.display_name}</div>
                <div className="text-[11px] font-mono text-[#64748b] mt-0.5">
                  {item.provider} · Secret: {item.has_secret ? "stored" : "none"}
                </div>
              </div>
              <StatusBadge status={item.status} />
            </div>

            {editing === item.provider ? (
              <div className="space-y-2.5 pt-2 border-t border-[#18212b]">
                <Input
                  type="password"
                  placeholder="API Key (stored encrypted at rest)"
                  value={apiKey}
                  onChange={(e) => setApiKey(e.target.value)}
                />
                {["openai", "anthropic", "openai_compatible"].includes(item.provider) && (
                  <Input
                    placeholder="Model name (e.g. gpt-4o-mini)"
                    value={model}
                    onChange={(e) => setModel(e.target.value)}
                  />
                )}
                {item.provider === "openai_compatible" && (
                  <Input
                    placeholder="Base URL (e.g. http://localhost:11434/v1)"
                    value={baseUrl}
                    onChange={(e) => setBaseUrl(e.target.value)}
                  />
                )}
                <div className="flex gap-2">
                  <Button size="sm" onClick={() => save(item.provider)}>Save Encrypted</Button>
                  <Button size="sm" variant="ghost" onClick={() => setEditing(null)}>Cancel</Button>
                </div>
              </div>
            ) : (
              <div className="flex gap-2 pt-2 border-t border-[#18212b]">
                <Button size="sm" variant="secondary" onClick={() => {
                  setEditing(item.provider);
                  setModel(item.public_settings?.model || "");
                  setBaseUrl(item.public_settings?.base_url || "");
                }}>
                  Configure
                </Button>
                <Button size="sm" variant="outline" onClick={() => test(item.provider)}>Test Status</Button>
              </div>
            )}

            {feedback[item.provider] && (
              <div className="text-[11px] font-mono text-[#22ff88]">{feedback[item.provider]}</div>
            )}
          </Card>
        ))}
      </div>
    </div>
  );
}
