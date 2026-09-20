"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useSettingsStore } from "@/lib/store/settings";

interface UseAvatarStreamOptions {
  onFrame?: (jpegBase64: string, frameIndex: number, timestamp: number) => void;
  onDone?: () => void;
  onError?: (error: string) => void;
  enabled?: boolean;
}

export function useAvatarStream(options: UseAvatarStreamOptions = {}) {
  const { onFrame, onDone, onError, enabled = true } = options;
  const selectedAvatarId = useSettingsStore((s) => s.selectedAvatarId);
  const avatarEnabled = useSettingsStore((s) => s.avatarEnabled);

  const wsRef = useRef<WebSocket | null>(null);
  const onFrameRef = useRef(onFrame);
  onFrameRef.current = onFrame;
  const onDoneRef = useRef(onDone);
  onDoneRef.current = onDone;
  const onErrorRef = useRef(onError);
  onErrorRef.current = onError;
  const avatarIdRef = useRef(selectedAvatarId);
  avatarIdRef.current = selectedAvatarId;

  const [connected, setConnected] = useState(false);
  const [streaming, setStreaming] = useState(false);

  const getWsUrl = useCallback(() => {
    if (typeof window === "undefined") return "";
    let host = window.location.host;
    const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
    const token = process.env.NEXT_PUBLIC_INTERNAL_TOKEN || "";
    // Next.js rewrites don't proxy WebSocket — go through nginx on port 80
    if (host.includes(":3000")) {
      host = host.replace(/:3000/, "");
    }
    return `${proto}//${host}/avatar/api/v1/animate/ws?token=${token}`;
  }, []);

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return;
    if (wsRef.current) {
      try { wsRef.current.close(); } catch {}
    }

    const id = avatarIdRef.current;
    if (!id || id.startsWith("vrm:")) return;

    const url = getWsUrl();
    if (!url) return;

    const ws = new WebSocket(url);

    ws.onopen = () => {
      setConnected(true);
      ws.send(JSON.stringify({
        type: "config",
        avatar_id: avatarIdRef.current,
        fps: 25,
        resolution: "256x256",
        sample_rate: 24000,
      }));
    };

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        if (data.type === "frame" && data.jpeg_base64) {
          onFrameRef.current?.(data.jpeg_base64, data.frame_index, data.timestamp);
        } else if (data.type === "done") {
          setStreaming(false);
          onDoneRef.current?.();
        } else if (data.type === "error") {
          onErrorRef.current?.(data.message || "Stream error");
        }
      } catch (e) {
        console.error("[AvatarStream] Parse error:", e);
      }
    };

    ws.onerror = (e) => {
      console.error("[AvatarStream] WS error:", e);
      onErrorRef.current?.("WebSocket connection error");
    };

    ws.onclose = () => {
      setConnected(false);
      setStreaming(false);
    };

    wsRef.current = ws;
  }, [getWsUrl]);

  const disconnect = useCallback(() => {
    if (wsRef.current) {
      try { wsRef.current.close(); } catch {}
      wsRef.current = null;
    }
    setConnected(false);
    setStreaming(false);
  }, []);

  useEffect(() => {
    if (!avatarEnabled || !enabled) return;
    const timer = setTimeout(connect, 500);
    return () => {
      clearTimeout(timer);
      disconnect();
    };
  }, [avatarEnabled, enabled, connect, disconnect]);

  const animate = useCallback(async (audioBlob: Blob): Promise<boolean> => {
    const ws = wsRef.current;
    if (!ws || ws.readyState !== WebSocket.OPEN) {
      onErrorRef.current?.("WebSocket not connected");
      return false;
    }

    try {
      setStreaming(true);

      const AudioCtx = (window as any).AudioContext || (window as any).webkitAudioContext;
      const ctx = new AudioCtx();
      const arrayBuf = await audioBlob.arrayBuffer();
      const audioBuffer = await ctx.decodeAudioData(arrayBuf);
      const sampleRate = audioBuffer.sampleRate;
      const pcmFloat = audioBuffer.getChannelData(0);

      const pcmInt16 = new Int16Array(pcmFloat.length);
      for (let i = 0; i < pcmFloat.length; i++) {
        const s = Math.max(-1, Math.min(1, pcmFloat[i]));
        pcmInt16[i] = s < 0 ? s * 0x8000 : s * 0x7FFF;
      }

      const chunkSize = 32768;
      const bytes = new Uint8Array(pcmInt16.buffer);
      for (let offset = 0; offset < bytes.length; offset += chunkSize) {
        const chunk = bytes.slice(offset, offset + chunkSize);
        ws.send(chunk);
      }

      ws.send(JSON.stringify({ type: "flush", sample_rate: sampleRate }));

      try { await ctx.close(); } catch {}
      return true;
    } catch (e) {
      console.error("[AvatarStream] Animate error:", e);
      onErrorRef.current?.("Failed to process audio");
      setStreaming(false);
      return false;
    }
  }, []);

  const reconnect = useCallback(() => {
    disconnect();
    setTimeout(connect, 100);
  }, [disconnect, connect]);

  return { connected, streaming, animate, connect, disconnect, reconnect };
}
