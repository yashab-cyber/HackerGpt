"use client";

import { useEffect, useState } from "react";
import { useAuthStore } from "@/stores/auth-store";

export interface WSEvent {
  event: string;
  assessment_id?: string;
  data?: Record<string, unknown>;
}

export function useAssessmentWebSocket(assessmentId: string | null, onEvent: (ev: WSEvent) => void) {
  const token = useAuthStore((s) => s.accessToken);
  const [connected, setConnected] = useState(false);

  useEffect(() => {
    if (!assessmentId || !token || typeof window === "undefined") return;
    const configured = process.env.NEXT_PUBLIC_WS_URL;
    const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
    const base = configured || `${proto}//${window.location.host}/api/v1`;
    const url = `${base.replace(/\/$/, "")}/ws/assessments/${assessmentId}?token=${encodeURIComponent(token)}`;

    let ws: WebSocket | null = null;
    try {
      ws = new WebSocket(url);
      ws.onopen = () => setConnected(true);
      ws.onclose = () => setConnected(false);
      ws.onmessage = (evt) => {
        try {
          onEvent(JSON.parse(evt.data));
        } catch {
          // ignore malformed messages
        }
      };
    } catch {
      setConnected(false);
    }

    return () => {
      ws?.close();
      setConnected(false);
    };
  }, [assessmentId, token]); // eslint-disable-line react-hooks/exhaustive-deps

  return { connected };
}
