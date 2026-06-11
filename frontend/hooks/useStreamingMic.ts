"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { floatToPCM16 } from "@/lib/utils/audio";

export type StreamingMicState = "idle" | "connecting" | "listening" | "processing" | "error";

export interface SpeechSegment {
  text: string;
  isFinal: boolean;
  timestamp: number;
}

interface UseStreamingMicOptions {
  sampleRate?: number;
  chunkSize?: number;
  onSpeechSegment?: (segment: SpeechSegment) => void;
  onAudioLevel?: (level: number) => void;
  onError?: (error: Error) => void;
  onStateChange?: (state: StreamingMicState) => void;
}

export function useStreamingMic(options: UseStreamingMicOptions = {}) {
  const {
    sampleRate = 16000,
    chunkSize = 4096,
    onSpeechSegment,
    onAudioLevel,
    onError,
    onStateChange,
  } = options;

  const [state, setState] = useState<StreamingMicState>("idle");
  const [audioLevel, setAudioLevel] = useState(0);
  const [partialText, setPartialText] = useState("");
  const [duration, setDuration] = useState(0);

  const streamRef = useRef<MediaStream | null>(null);
  const audioContextRef = useRef<AudioContext | null>(null);
  const workletNodeRef = useRef<AudioWorkletNode | null>(null);
  const sourceRef = useRef<MediaStreamAudioSourceNode | null>(null);
  const analyserRef = useRef<AnalyserNode | null>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const startTimeRef = useRef<number>(0);
  const timerRef = useRef<NodeJS.Timeout | null>(null);
  const isRunningRef = useRef(false);
  const reconnectTimeoutRef = useRef<NodeJS.Timeout | null>(null);

  // Track latest callbacks via refs to avoid stale closures
  const onSpeechSegmentRef = useRef(onSpeechSegment);
  onSpeechSegmentRef.current = onSpeechSegment;
  const onAudioLevelRef = useRef(onAudioLevel);
  onAudioLevelRef.current = onAudioLevel;
  const onErrorRef = useRef(onError);
  onErrorRef.current = onError;
  const onStateChangeRef = useRef(onStateChange);
  onStateChangeRef.current = onStateChange;

  const updateState = useCallback((newState: StreamingMicState) => {
    setState(newState);
    onStateChangeRef.current?.(newState);
  }, []);

  const getSttWsUrl = useCallback(() => {
    if (typeof window === "undefined") return "";
    const base = process.env.NEXT_PUBLIC_STT_SERVICE_URL || `http://${window.location.hostname}/stt`;
    return base.replace(/^http/, "ws") + "/v1/ws";
  }, []);

  const connectWs = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return;
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }

    const url = getSttWsUrl();
    if (!url) {
      updateState("error");
      onErrorRef.current?.(new Error("STT WebSocket URL not configured"));
      return;
    }

    const ws = new WebSocket(url);

    ws.onopen = () => {
      // Send config
      ws.send(JSON.stringify({
        type: "config",
        language: "uk",
        vad_filter: true,
        word_timestamps: false,
      }));
    };

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        if (data.type === "ready") {
          updateState("listening");
        } else if (data.type === "transcript") {
          if (data.is_final) {
            setPartialText("");
            onSpeechSegmentRef.current?.({
              text: data.text,
              isFinal: true,
              timestamp: Date.now(),
            });
          } else {
            setPartialText(data.text || "");
            onSpeechSegmentRef.current?.({
              text: data.text || "",
              isFinal: false,
              timestamp: Date.now(),
            });
          }
        } else if (data.type === "error") {
          console.error("STT WS error:", data.error);
        }
      } catch (e) {
        console.error("Failed to parse STT WS message", e);
      }
    };

    ws.onerror = (e) => {
      console.error("STT WS connection error", e);
    };

    ws.onclose = () => {
      if (isRunningRef.current) {
        // Auto-reconnect after 2s
        reconnectTimeoutRef.current = setTimeout(() => {
          if (isRunningRef.current) {
            connectWs();
          }
        }, 2000);
      }
    };

    wsRef.current = ws;
  }, [getSttWsUrl, updateState]);

  const stop = useCallback(async () => {
    isRunningRef.current = false;

    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
      reconnectTimeoutRef.current = null;
    }

    // Stop Worklet
    if (workletNodeRef.current) {
      workletNodeRef.current.port.postMessage({ type: "stop" });
      workletNodeRef.current.disconnect();
      workletNodeRef.current = null;
    }

    // Stop source
    if (sourceRef.current) {
      sourceRef.current.disconnect();
      sourceRef.current = null;
    }

    // Stop analyser
    if (analyserRef.current) {
      analyserRef.current.disconnect();
      analyserRef.current = null;
    }

    // Close AudioContext
    if (audioContextRef.current && audioContextRef.current.state !== "closed") {
      await audioContextRef.current.close();
      audioContextRef.current = null;
    }

    // Stop tracks
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }

    // Close WS
    if (wsRef.current) {
      wsRef.current.send(JSON.stringify({ type: "close" }));
      wsRef.current.close();
      wsRef.current = null;
    }

    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }

    updateState("idle");
    setAudioLevel(0);
    setPartialText("");
    setDuration(0);
  }, [updateState]);

  const start = useCallback(async () => {
    if (isRunningRef.current) return;

    try {
      updateState("connecting");

      // Get microphone stream
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
          sampleRate,
          channelCount: 1,
        },
      });

      streamRef.current = stream;

      // Create AudioContext
      const AudioCtx =
        (window as unknown as { AudioContext: typeof AudioContext; webkitAudioContext: typeof AudioContext }).AudioContext ||
        (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
      const audioCtx = new AudioCtx({ sampleRate });
      audioContextRef.current = audioCtx;

      // Load AudioWorklet processor
      await audioCtx.audioWorklet.addModule("/pcm-processor.js");

      // Create nodes
      const source = audioCtx.createMediaStreamSource(stream);
      sourceRef.current = source;

      const workletNode = new AudioWorkletNode(audioCtx, "pcm-processor", {
        processorOptions: { chunkSize },
      });
      workletNodeRef.current = workletNode;

      const analyser = audioCtx.createAnalyser();
      analyser.fftSize = 256;
      analyserRef.current = analyser;

      // Connect: source -> worklet -> analyser -> destination
      source.connect(workletNode);
      workletNode.connect(analyser);
      analyser.connect(audioCtx.destination);

      // Handle worklet messages (PCM chunks)
      workletNode.port.onmessage = (e) => {
        if (e.data.type === "chunk" && wsRef.current?.readyState === WebSocket.OPEN) {
          // Send PCM16 bytes to STT WebSocket
          wsRef.current.send(e.data.pcm16);
        }
      };

      // Audio level monitoring
      const dataArray = new Uint8Array(analyser.frequencyBinCount);
      let lastLevelTime = 0;

      const updateLevel = () => {
        if (!isRunningRef.current) return;
        analyser.getByteFrequencyData(dataArray);
        let sum = 0;
        for (let i = 0; i < dataArray.length; i++) sum += dataArray[i];
        const avg = sum / dataArray.length / 255;
        const now = Date.now();
        if (now - lastLevelTime > 50) {
          setAudioLevel(avg);
          onAudioLevelRef.current?.(avg);
          lastLevelTime = now;
        }
        requestAnimationFrame(updateLevel);
      };
      requestAnimationFrame(updateLevel);

      // Connect STT WebSocket
      connectWs();

      // Start worklet
      workletNode.port.postMessage({ type: "start" });

      isRunningRef.current = true;
      startTimeRef.current = Date.now();
      updateState("listening");

      // Duration timer
      timerRef.current = setInterval(() => {
        setDuration(Math.floor((Date.now() - startTimeRef.current) / 1000));
      }, 200);
    } catch (e) {
      const err = e as Error;
      console.error("Streaming mic start failed", err);
      updateState("error");
      onErrorRef.current?.(err);
      // Cleanup on error
      await stop();
    }
  }, [sampleRate, chunkSize, connectWs, stop, updateState]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      isRunningRef.current = false;
      if (reconnectTimeoutRef.current) clearTimeout(reconnectTimeoutRef.current);
      if (timerRef.current) clearInterval(timerRef.current);
      if (workletNodeRef.current) workletNodeRef.current.disconnect();
      if (sourceRef.current) sourceRef.current.disconnect();
      if (analyserRef.current) analyserRef.current.disconnect();
      if (audioContextRef.current && audioContextRef.current.state !== "closed") {
        void audioContextRef.current.close();
      }
      if (streamRef.current) streamRef.current.getTracks().forEach((t) => t.stop());
      if (wsRef.current) wsRef.current.close();
    };
  }, []);

  return {
    state,
    audioLevel,
    partialText,
    duration,
    start,
    stop,
  };
}
