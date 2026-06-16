"use client";

import { useCallback, useRef, useState } from "react";

interface UseAvatarAudioReturn {
  analyserNode: AnalyserNode | null;
  play: (blob: Blob) => Promise<void>;
  stop: () => void;
  isPlaying: boolean;
}

export function useAvatarAudio(): UseAvatarAudioReturn {
  const audioCtxRef = useRef<AudioContext | null>(null);
  const sourceRef = useRef<AudioBufferSourceNode | null>(null);
  const analyserRef = useRef<AnalyserNode | null>(null);
  const [isPlaying, setIsPlaying] = useState(false);
  const [analyserNode, setAnalyserNode] = useState<AnalyserNode | null>(null);

  const getCtx = useCallback(() => {
    if (!audioCtxRef.current || audioCtxRef.current.state === "closed") {
      const AudioCtx =
        (window as any).AudioContext || (window as any).webkitAudioContext;
      audioCtxRef.current = new AudioCtx();
    }
    return audioCtxRef.current;
  }, []);

  const getAnalyser = useCallback(() => {
    if (analyserRef.current) return analyserRef.current;
    const ctx = getCtx();
    if (!ctx) return null;
    const analyser = ctx.createAnalyser();
    analyser.fftSize = 256;
    analyser.smoothingTimeConstant = 0.5;
    analyserRef.current = analyser;
    setAnalyserNode(analyser);
    return analyser;
  }, [getCtx]);

  const play = useCallback(
    async (blob: Blob) => {
      try {
        const ctx = getCtx();
        if (!ctx) throw new Error("Failed to create AudioContext");
        if (ctx.state === "suspended") await ctx.resume();

        if (sourceRef.current) {
          try {
            sourceRef.current.stop();
          } catch {}
          sourceRef.current.disconnect();
        }

        const arrayBuf = await blob.arrayBuffer();
        const audioBuffer = await ctx.decodeAudioData(arrayBuf);

        const source = ctx.createBufferSource();
        source.buffer = audioBuffer;

        const analyser = getAnalyser();
        if (analyser) {
          source.connect(analyser);
          analyser.connect(ctx.destination);
        } else {
          source.connect(ctx.destination);
        }

        source.onended = () => {
          setIsPlaying(false);
          sourceRef.current = null;
        };

        sourceRef.current = source;
        setIsPlaying(true);
        source.start(0);
      } catch (e) {
        console.error("[AvatarAudio] Play error:", e);
        setIsPlaying(false);
      }
    },
    [getCtx, getAnalyser],
  );

  const stop = useCallback(() => {
    if (sourceRef.current) {
      try {
        sourceRef.current.stop();
      } catch {}
      sourceRef.current.disconnect();
      sourceRef.current = null;
    }
    analyserRef.current = null;
    setAnalyserNode(null);
    setIsPlaying(false);
  }, []);

  return { analyserNode, play, stop, isPlaying };
}
