"use client";

import { useCallback, useEffect, useRef, useState } from "react";

interface UseAudioPlaybackOptions {
  onEnd?: () => void;
  onStart?: () => void;
  onError?: (error: Error) => void;
}

export function useAudioPlayback(options: UseAudioPlaybackOptions = {}) {
  const { onEnd, onStart, onError } = options;
  const [isPlaying, setIsPlaying] = useState(false);

  const audioCtxRef = useRef<AudioContext | null>(null);
  const sourceRef = useRef<AudioBufferSourceNode | null>(null);

  // Stable refs to avoid stale closures
  const onEndRef = useRef(onEnd);
  onEndRef.current = onEnd;
  const onStartRef = useRef(onStart);
  onStartRef.current = onStart;
  const onErrorRef = useRef(onError);
  onErrorRef.current = onError;

  const getCtx = useCallback(() => {
    if (!audioCtxRef.current || audioCtxRef.current.state === "closed") {
      const AudioCtx = (window as any).AudioContext || (window as any).webkitAudioContext;
      audioCtxRef.current = new AudioCtx();
    }
    return audioCtxRef.current;
  }, []);

  const play = useCallback(async (source: string | Blob) => {
    try {
      console.log("[AudioPlayback] play() called, source type:", typeof source, source instanceof Blob ? `Blob size=${source.size} type=${source.type}` : source.substring?.(0, 50));
      const ctx = getCtx();
      if (!ctx) throw new Error("Failed to create AudioContext");
      console.log("[AudioPlayback] ctx state:", ctx.state);

      if (ctx.state === "suspended") {
        await ctx.resume();
      }

      // Stop previous
      if (sourceRef.current) {
        try { sourceRef.current.stop(); } catch {}
        sourceRef.current.disconnect();
        sourceRef.current = null;
      }

      let audioBuffer: AudioBuffer;

      if (typeof source === "string") {
        const resp = await fetch(source);
        const arrayBuf = await resp.arrayBuffer();
        audioBuffer = await ctx.decodeAudioData(arrayBuf);
      } else {
        const arrayBuf = await source.arrayBuffer();
        audioBuffer = await ctx.decodeAudioData(arrayBuf);
      }

      const sourceNode = ctx.createBufferSource();
      sourceNode.buffer = audioBuffer;
      sourceNode.connect(ctx.destination);
      sourceRef.current = sourceNode;

      console.log("[AudioPlayback] audio decoded, duration:", audioBuffer.duration, "channels:", audioBuffer.numberOfChannels, "sampleRate:", audioBuffer.sampleRate);

      sourceNode.onended = () => {
        setIsPlaying(false);
        onEndRef.current?.();
      };

      setIsPlaying(true);
      onStartRef.current?.();
      console.log("[AudioPlayback] starting playback...");
      sourceNode.start(0);
      console.log("[AudioPlayback] playback started successfully");
    } catch (e) {
      const err = e as Error;
      console.error("[AudioPlayback] Error:", err);
      setIsPlaying(false);
      onErrorRef.current?.(err);
    }
  }, [getCtx]);

  const stop = useCallback(() => {
    if (sourceRef.current) {
      try { sourceRef.current.stop(); } catch {}
      sourceRef.current.disconnect();
      sourceRef.current = null;
    }
    setIsPlaying(false);
  }, []);

  const pause = useCallback(() => {
    if (audioCtxRef.current && audioCtxRef.current.state === "running") {
      audioCtxRef.current.suspend();
    }
  }, []);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (sourceRef.current) {
        try { sourceRef.current.stop(); } catch {}
      }
      if (audioCtxRef.current && audioCtxRef.current.state !== "closed") {
        audioCtxRef.current.close();
      }
    };
  }, []);

  return {
    isPlaying,
    play,
    pause,
    stop,
  };
}
