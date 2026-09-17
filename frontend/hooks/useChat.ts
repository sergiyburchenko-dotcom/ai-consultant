"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useChatStore } from "@/lib/store/chat";
import { useSettingsStore } from "@/lib/store/settings";
import type { ChatChunk } from "@/lib/types/chat";

export function useChat() {
  const {
    currentSessionId,
    isStreaming,
    streamingMessageId,
    createSession,
    addMessage,
    updateMessage,
    appendToMessage,
    clearHistory,
    setStreaming,
  } = useChatStore();

  const ttsEnabled = useSettingsStore((s) => s.ttsEnabled);
  const streamEnabled = useSettingsStore((s) => s.streamResponses);

  const wsRef = useRef<WebSocket | null>(null);
  const handleChunkRef = useRef<(chunk: ChatChunk) => void>(() => {});
  const reconnectDelayRef = useRef(1000);
  const reconnectTimerRef = useRef<NodeJS.Timeout | null>(null);
  const [connected, setConnected] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const getWsBase = () => {
    if (typeof window === "undefined") return "";
    if (process.env.NEXT_PUBLIC_WS_URL) return process.env.NEXT_PUBLIC_WS_URL;
    const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
    return `${proto}//${window.location.host}/ws`;
  };

  // Always-fresh handleChunk via ref
  handleChunkRef.current = (chunk: ChatChunk) => {
    const sessionId = useChatStore.getState().currentSessionId;
    const msgId = useChatStore.getState().streamingMessageId;
    if (!sessionId) return;

    switch (chunk.type) {
      case "content": {
        const text = chunk.delta || (chunk as any).content || "";
        if (text && msgId) {
          appendToMessage(sessionId, msgId, text);
        }
        break;
      }
      case "metadata": {
        if (msgId && chunk.metadata) {
          updateMessage(sessionId, msgId, {
            metadata: { ...chunk.metadata },
          });
        }
        break;
      }
      case "audio": {
        if (msgId && chunk.audio_url) {
          updateMessage(sessionId, msgId, {
            metadata: { audio_url: chunk.audio_url },
          });
        }
        break;
      }
      case "avatar":
      case "video": {
        const videoUrl = chunk.avatar_video_url || (chunk as any).video_url;
        if (videoUrl && msgId) {
          updateMessage(sessionId, msgId, {
            metadata: { avatar_video_url: videoUrl },
          });
        }
        break;
      }
      case "done":
      case "end": {
        setStreaming(false);
        break;
      }
      case "error": {
        setError(chunk.error || "Unknown error");
        setStreaming(false);
        break;
      }
    }
  };

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return;
    if (wsRef.current) wsRef.current.close();

    const base = getWsBase();
    if (!base) return;

    const ws = new WebSocket(`${base}/api/v1/chat/ws`);

    ws.onopen = () => {
      setConnected(true);
      setError(null);
      reconnectDelayRef.current = 1000;
    };

    ws.onclose = () => {
      setConnected(false);
      const delay = Math.min(reconnectDelayRef.current, 30000);
      reconnectDelayRef.current = delay * 2;
      reconnectTimerRef.current = setTimeout(() => {
        if (!wsRef.current || wsRef.current === ws) connect();
      }, delay);
    };

    ws.onerror = (e) => {
      console.error("Chat WS error", e);
      setError("WebSocket connection error");
    };

    ws.onmessage = (event) => {
      try {
        const data: ChatChunk = JSON.parse(event.data);
        handleChunkRef.current(data);
      } catch (e) {
        console.error("Failed to parse WS message", e);
      }
    };

    wsRef.current = ws;
  }, []);

  // Ensure session
  useEffect(() => {
    if (!currentSessionId) {
      createSession();
    }
  }, [currentSessionId, createSession]);

  // Auto-connect on mount
  useEffect(() => {
    connect();
    return () => {
      if (reconnectTimerRef.current) {
        clearTimeout(reconnectTimerRef.current);
      }
      if (wsRef.current) {
        wsRef.current.close();
        wsRef.current = null;
      }
    };
  }, [connect]);

  const sendMessage = useCallback(
    async (text: string) => {
      if (!text.trim() || isStreaming) return;
      setError(null);

      const sessionId = useChatStore.getState().currentSessionId;
      if (!sessionId) return;

      addMessage(sessionId, { role: "user", content: text });

      const assistantId = addMessage(sessionId, {
        role: "assistant",
        content: "",
      });

      setStreaming(true, assistantId);

      if (wsRef.current?.readyState === WebSocket.OPEN && streamEnabled) {
        wsRef.current.send(
          JSON.stringify({
            type: "message",
            content: text,
            session_id: sessionId,
            tts: ttsEnabled,
          }),
        );
      } else {
        try {
          const { backendApi } = await import("@/lib/api/backend");
          const response = await backendApi.sendMessage({
            message: text,
            session_id: sessionId,
            tts: ttsEnabled,
            stream: false,
          });

          updateMessage(sessionId, assistantId, {
            content: response.content,
            metadata: response.metadata,
          });
        } catch (e) {
          setError((e as { message?: string })?.message || "Failed to send message");
        } finally {
          setStreaming(false);
        }
      }
    },
    [isStreaming, addMessage, setStreaming, ttsEnabled, streamEnabled, updateMessage],
  );

  const stop = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: "stop" }));
    }
    setStreaming(false);
  }, [setStreaming]);

  const clearChat = useCallback(() => {
    const sessionId = useChatStore.getState().currentSessionId;
    if (sessionId) {
      clearHistory(sessionId);
    }
  }, [clearHistory]);

  return {
    sendMessage,
    stop,
    clearChat,
    connected,
    isStreaming,
    error,
    clearError: () => setError(null),
  };
}
