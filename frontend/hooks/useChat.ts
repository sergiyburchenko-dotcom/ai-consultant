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
    setStreaming,
  } = useChatStore();

  const ttsEnabled = useSettingsStore((s) => s.ttsEnabled);
  const streamEnabled = useSettingsStore((s) => s.streamResponses);

  const wsRef = useRef<WebSocket | null>(null);
  const [connected, setConnected] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const getWsBase = () => {
    if (typeof window === "undefined") return "";
    return process.env.NEXT_PUBLIC_WS_URL || `ws://${window.location.host}`;
  };

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return;
    if (wsRef.current) wsRef.current.close();

    const base = getWsBase();
    if (!base) return;

    const ws = new WebSocket(`${base}/api/v1/chat/chat/ws`);

    ws.onopen = () => {
      setConnected(true);
      setError(null);
    };

    ws.onclose = () => {
      setConnected(false);
      // Auto-reconnect after delay
      setTimeout(() => {
        if (!wsRef.current || wsRef.current === ws) connect();
      }, 3000);
    };

    ws.onerror = (e) => {
      console.error("Chat WS error", e);
      setError("WebSocket connection error");
    };

    ws.onmessage = (event) => {
      try {
        const data: ChatChunk = JSON.parse(event.data);
        handleChunk(data);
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
      if (wsRef.current) {
        wsRef.current.close();
        wsRef.current = null;
      }
    };
  }, [connect]);

  const handleChunk = useCallback(
    (chunk: ChatChunk) => {
      const sessionId = useChatStore.getState().currentSessionId;
      if (!sessionId) return;

      switch (chunk.type) {
        case "content": {
          const text = chunk.delta || (chunk as any).content || "";
          if (text && streamingMessageId) {
            appendToMessage(sessionId, streamingMessageId, text);
          }
          break;
        }
        case "metadata": {
          if (streamingMessageId && chunk.metadata) {
            updateMessage(sessionId, streamingMessageId, {
              metadata: { ...chunk.metadata },
            });
          }
          break;
        }
        case "audio": {
          if (streamingMessageId && chunk.audio_url) {
            updateMessage(sessionId, streamingMessageId, {
              metadata: { audio_url: chunk.audio_url },
            });
          }
          break;
        }
        case "avatar":
        case "video": {
          const videoUrl = chunk.avatar_video_url || (chunk as any).video_url;
          if (videoUrl && streamingMessageId) {
            updateMessage(sessionId, streamingMessageId, {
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
    },
    [streamingMessageId, appendToMessage, updateMessage, setStreaming],
  );

  // Connect on mount
  useEffect(() => {
    connect();
    return () => {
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

      // Add user message
      addMessage(sessionId, { role: "user", content: text });

      // Add placeholder assistant message
      const assistantId = addMessage(sessionId, {
        role: "assistant",
        content: "",
      });

      setStreaming(true, assistantId);

      // Send via WebSocket if connected, else HTTP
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
        // Fallback to HTTP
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

  return {
    sendMessage,
    stop,
    connected,
    isStreaming,
    error,
    clearError: () => setError(null),
  };
}
