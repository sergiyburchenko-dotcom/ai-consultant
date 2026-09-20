"use client";

import { useCallback, useEffect, useRef, useState } from "react";

export type StreamingMicState = "idle" | "connecting" | "listening" | "processing" | "error";

export interface SpeechSegment {
  text: string;
  isFinal: boolean;
  timestamp: number;
}

interface UseStreamingMicOptions {
  sampleRate?: number;
  silenceThreshold?: number;
  silenceDuration?: number;
  onSpeechSegment?: (segment: SpeechSegment) => void;
  onAudioLevel?: (level: number) => void;
  onError?: (error: Error) => void;
  onStateChange?: (state: StreamingMicState) => void;
}

export function useStreamingMic(options: UseStreamingMicOptions = {}) {
  const {
    sampleRate = 16000,
    silenceThreshold = 0.008,
    silenceDuration = 1500,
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
  const silenceTimerRef = useRef<NodeJS.Timeout | null>(null);
  const isRunningRef = useRef(false);
  const hasSpeechRef = useRef(false);
  const reconnectTimeoutRef = useRef<NodeJS.Timeout | null>(null);

  const onSpeechSegmentRef = useRef(onSpeechSegment);
  onSpeechSegmentRef.current = onSpeechSegment;
  const onAudioLevelRef = useRef(onAudioLevel);
  onAudioLevelRef.current = onAudioLevel;
  const onErrorRef = useRef(onError);
  onErrorRef.current = onError;

  const updateState = useCallback((newState: StreamingMicState) => {
    setState(newState);
    onStateChange?.(newState);
  }, []);

  const sendTranscribe = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      console.log("[StreamingMic] Sending transcribe request");
      wsRef.current.send(JSON.stringify({ type: "transcribe" }));
      hasSpeechRef.current = false;
    }
  }, []);

  const getSttWsUrl = useCallback(() => {
    if (typeof window === "undefined") return "";
    const base = process.env.NEXT_PUBLIC_STT_SERVICE_URL || `http://${window.location.hostname}/stt`;
    return base.replace(/^http/, "ws") + "/v1/ws";
  }, []);

  const connectWs = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return;
    if (wsRef.current) {
      try { wsRef.current.close(); } catch {}
      wsRef.current = null;
    }

    const url = getSttWsUrl();
    if (!url) {
      updateState("error");
      onErrorRef.current?.(new Error("STT WebSocket URL not configured"));
      return;
    }

    console.log("[StreamingMic] Connecting to", url);
    const ws = new WebSocket(url);

    ws.onopen = () => {
      console.log("[StreamingMic] WS connected, sending config");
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
          console.log("[StreamingMic] STT ready, listening...");
          updateState("listening");
        } else if (data.type === "transcript") {
          if (data.is_final) {
            console.log("[StreamingMic] Final transcript:", data.text);
            setPartialText("");
            onSpeechSegmentRef.current?.({
              text: data.text || "",
              isFinal: true,
              timestamp: Date.now(),
            });
          } else {
            setPartialText(data.text || "");
          }
        } else if (data.type === "error") {
          console.error("[StreamingMic] STT error:", data.error);
        }
      } catch (e) {
        console.error("[StreamingMic] Parse error", e);
      }
    };

    ws.onerror = (e) => {
      console.error("[StreamingMic] WS error", e);
    };

    ws.onclose = (e) => {
      console.log("[StreamingMic] WS closed", e.code, e.reason);
      if (isRunningRef.current) {
        reconnectTimeoutRef.current = setTimeout(() => {
          if (isRunningRef.current) connectWs();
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
    if (silenceTimerRef.current) {
      clearTimeout(silenceTimerRef.current);
      silenceTimerRef.current = null;
    }

    // Request final transcription before closing
    sendTranscribe();

    if (workletNodeRef.current) {
      workletNodeRef.current.port.postMessage({ type: "stop" });
      workletNodeRef.current.disconnect();
      workletNodeRef.current = null;
    }
    if (sourceRef.current) {
      sourceRef.current.disconnect();
      sourceRef.current = null;
    }
    if (analyserRef.current) {
      analyserRef.current.disconnect();
      analyserRef.current = null;
    }
    if (audioContextRef.current && audioContextRef.current.state !== "closed") {
      await audioContextRef.current.close();
      audioContextRef.current = null;
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
    if (wsRef.current) {
      try {
        wsRef.current.send(JSON.stringify({ type: "close" }));
        wsRef.current.close();
      } catch {}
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
    hasSpeechRef.current = false;
  }, [updateState, sendTranscribe]);

  const start = useCallback(async () => {
    if (isRunningRef.current) return;

    // Mic requires a secure context (HTTPS or localhost). Plain HTTP over IP
    // leaves navigator.mediaDevices undefined — fail loudly in Ukrainian.
    if (
      typeof navigator === "undefined" ||
      !navigator.mediaDevices?.getUserMedia
    ) {
      const err = new Error(
        "Мікрофон недоступний: відкрий сайт через HTTPS (або localhost). Звичайний HTTP блокує доступ до мікрофона."
      );
      updateState("error");
      onErrorRef.current?.(err);
      return;
    }

    try {
      updateState("connecting");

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

      const AudioCtx =
        (window as unknown as { AudioContext: typeof AudioContext; webkitAudioContext: typeof AudioContext }).AudioContext ||
        (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
      const audioCtx = new AudioCtx({ sampleRate });
      audioContextRef.current = audioCtx;

      await audioCtx.audioWorklet.addModule("/pcm-processor.js");

      const source = audioCtx.createMediaStreamSource(stream);
      sourceRef.current = source;

      const workletNode = new AudioWorkletNode(audioCtx, "pcm-processor", {
        processorOptions: { chunkSize: 4096 },
      });
      workletNodeRef.current = workletNode;

      const analyser = audioCtx.createAnalyser();
      analyser.fftSize = 256;
      analyserRef.current = analyser;

      source.connect(workletNode);
      workletNode.connect(analyser);
      // NOTE: analyser is intentionally NOT connected to destination —
      // that would play the microphone back through the speakers (echo).

      workletNode.port.onmessage = (e) => {
        if (e.data.type === "chunk" && wsRef.current?.readyState === WebSocket.OPEN) {
          wsRef.current.send(e.data.pcm16);
        }
      };

      // Connect STT WS
      connectWs();

      // Start worklet
      workletNode.port.postMessage({ type: "start" });

      isRunningRef.current = true;
      startTimeRef.current = Date.now();
      updateState("listening");

      // Audio level + silence detection
      const dataArray = new Uint8Array(analyser.frequencyBinCount);
      let lastSoundTime = Date.now();
      let lastLevelTime = 0;

      const monitor = () => {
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

        // Silence detection
        if (avg > silenceThreshold) {
          hasSpeechRef.current = true;
          lastSoundTime = now;
          if (silenceTimerRef.current) {
            clearTimeout(silenceTimerRef.current);
            silenceTimerRef.current = null;
          }
        } else if (hasSpeechRef.current && now - lastSoundTime > silenceDuration) {
          // Speech ended → request transcription
          console.log("[StreamingMic] Silence detected after", now - lastSoundTime, "ms, sending transcribe");
          sendTranscribe();
          lastSoundTime = now;
          silenceTimerRef.current = null;
        }

        requestAnimationFrame(monitor);
      };
      requestAnimationFrame(monitor);

      // Duration timer
      timerRef.current = setInterval(() => {
        const elapsed = Math.floor((Date.now() - startTimeRef.current) / 1000);
        setDuration(elapsed);

        // Auto-send if no speech for 5 seconds
        if (hasSpeechRef.current) {
          const timeSinceLastSound = Date.now() - lastSoundTime;
          if (timeSinceLastSound > 5000) {
            console.log("[StreamingMic] Auto-send timeout, last sound", timeSinceLastSound, "ms ago");
            sendTranscribe();
          }
        }
      }, 200);
    } catch (e) {
      const err = e as Error;
      console.error("[StreamingMic] Start failed", err);
      updateState("error");
      onErrorRef.current?.(err);
      await stop();
    }
  }, [sampleRate, connectWs, stop, updateState, silenceThreshold, silenceDuration, sendTranscribe]);

  useEffect(() => {
    return () => {
      isRunningRef.current = false;
      if (reconnectTimeoutRef.current) clearTimeout(reconnectTimeoutRef.current);
      if (silenceTimerRef.current) clearTimeout(silenceTimerRef.current);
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
