"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { floatToPCM16, audioBufferToWav } from "@/lib/utils/audio";

export type RecordingState = "idle" | "recording" | "processing" | "error";

interface UseMicrophoneOptions {
  sampleRate?: number;
  onStop?: (audioBlob: Blob) => void | Promise<void>;
  onError?: (error: Error) => void;
  silenceThreshold?: number;
  silenceDuration?: number; // ms of silence to auto-stop
}

export function useMicrophone(options: UseMicrophoneOptions = {}) {
  const {
    sampleRate = 16000,
    onStop,
    onError,
    silenceThreshold = 0.01,
    silenceDuration = 1500,
  } = options;

  const [state, setState] = useState<RecordingState>("idle");
  const [duration, setDuration] = useState(0);
  const [audioLevel, setAudioLevel] = useState(0);
  const [error, setError] = useState<string | null>(null);

  const streamRef = useRef<MediaStream | null>(null);
  const audioContextRef = useRef<AudioContext | null>(null);
  const analyserRef = useRef<AnalyserNode | null>(null);
  const processorRef = useRef<ScriptProcessorNode | null>(null);
  const chunksRef = useRef<Float32Array[]>([]);
  const startTimeRef = useRef<number>(0);
  const timerRef = useRef<NodeJS.Timeout | null>(null);
  const silenceTimerRef = useRef<NodeJS.Timeout | null>(null);
  const isRecordingRef = useRef(false);

  const stop = useCallback(async () => {
    if (!isRecordingRef.current) return;
    isRecordingRef.current = false;
    setState("processing");

    // Stop tracks
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }

    // Disconnect audio nodes
    if (processorRef.current) {
      processorRef.current.disconnect();
      processorRef.current = null;
    }
    if (analyserRef.current) {
      analyserRef.current.disconnect();
      analyserRef.current = null;
    }
    if (audioContextRef.current && audioContextRef.current.state !== "closed") {
      await audioContextRef.current.close();
      audioContextRef.current = null;
    }

    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
    if (silenceTimerRef.current) {
      clearTimeout(silenceTimerRef.current);
      silenceTimerRef.current = null;
    }

    // Build WAV blob
    if (chunksRef.current.length > 0) {
      const totalLength = chunksRef.current.reduce((sum, c) => sum + c.length, 0);
      const combined = new Float32Array(totalLength);
      let offset = 0;
      for (const chunk of chunksRef.current) {
        combined.set(chunk, offset);
        offset += chunk.length;
      }
      chunksRef.current = [];

      const audioBuffer = new AudioContext().createBuffer(1, combined.length, sampleRate);
      audioBuffer.copyToChannel(combined, 0);
      const wavBlob = audioBufferToWav(audioBuffer);

      if (onStop) await onStop(wavBlob);
    }

    setState("idle");
    setDuration(0);
    setAudioLevel(0);
  }, [sampleRate, onStop]);

  const start = useCallback(async () => {
    setError(null);

    try {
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

      const source = audioCtx.createMediaStreamSource(stream);
      const analyser = audioCtx.createAnalyser();
      analyser.fftSize = 256;
      analyserRef.current = analyser;
      source.connect(analyser);

      const processor = audioCtx.createScriptProcessor(4096, 1, 1);
      processorRef.current = processor;

      chunksRef.current = [];
      let lastSoundTime = Date.now();

      processor.onaudioprocess = (e) => {
        if (!isRecordingRef.current) return;
        const input = e.inputBuffer.getChannelData(0);
        chunksRef.current.push(new Float32Array(input));

        // Audio level
        let sum = 0;
        for (let i = 0; i < input.length; i++) sum += input[i] * input[i];
        const rms = Math.sqrt(sum / input.length);
        setAudioLevel(Math.min(1, rms * 5));

        // Silence detection
        if (rms > silenceThreshold) {
          lastSoundTime = Date.now();
          if (silenceTimerRef.current) {
            clearTimeout(silenceTimerRef.current);
            silenceTimerRef.current = null;
          }
        } else if (Date.now() - lastSoundTime > silenceDuration) {
          // Auto-stop on silence
          if (isRecordingRef.current) {
            void stop();
          }
        }
      };

      source.connect(processor);
      processor.connect(audioCtx.destination);

      isRecordingRef.current = true;
      startTimeRef.current = Date.now();
      setState("recording");

      timerRef.current = setInterval(() => {
        setDuration(Math.floor((Date.now() - startTimeRef.current) / 1000));
      }, 100);
    } catch (e) {
      const err = e as Error;
      setError(err.message);
      setState("error");
      if (onError) onError(err);
    }
  }, [sampleRate, silenceThreshold, silenceDuration, stop, onError]);

  useEffect(() => {
    return () => {
      // Cleanup on unmount
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((t) => t.stop());
      }
      if (audioContextRef.current && audioContextRef.current.state !== "closed") {
        void audioContextRef.current.close();
      }
      if (timerRef.current) clearInterval(timerRef.current);
      if (silenceTimerRef.current) clearTimeout(silenceTimerRef.current);
    };
  }, []);

  return { state, duration, audioLevel, error, start, stop };
}
