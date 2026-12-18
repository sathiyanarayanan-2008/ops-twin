"use client";

import { useEffect, useRef, useState } from "react";
import { getStoredToken, WS_BASE_URL } from "@/lib/api";

export interface WsEventMessage {
  event: string;
  project_id: number;
  data: Record<string, unknown>;
}

export function useProjectWebSocket(
  projectId: number | undefined,
  onEvent: (msg: WsEventMessage) => void
) {
  const [connected, setConnected] = useState(false);
  const onEventRef = useRef(onEvent);
  onEventRef.current = onEvent;

  useEffect(() => {
    if (!projectId) return;
    const token = getStoredToken();
    if (!token) return;

    let ws: WebSocket | null = null;
    let closed = false;
    let retryTimer: ReturnType<typeof setTimeout> | null = null;

    const connect = () => {
      if (closed) return;
      try {
        ws = new WebSocket(`${WS_BASE_URL}/${projectId}?token=${encodeURIComponent(token)}`);
        ws.onopen = () => setConnected(true);
        ws.onclose = () => {
          setConnected(false);
          if (!closed) {
            retryTimer = setTimeout(connect, 4000);
          }
        };
        ws.onerror = () => {
          setConnected(false);
        };
        ws.onmessage = (evt) => {
          try {
            const parsed = JSON.parse(evt.data) as WsEventMessage;
            onEventRef.current(parsed);
          } catch {
            // ignore malformed frame
          }
        };
      } catch {
        setConnected(false);
      }
    };

    connect();
    return () => {
      closed = true;
      if (retryTimer) clearTimeout(retryTimer);
      if (ws) ws.close();
    };
  }, [projectId]);

  return { connected };
}
