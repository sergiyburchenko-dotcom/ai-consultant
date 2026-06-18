"use client";

import { useCallback, useRef, useState } from "react";

interface UseAvatarAudioReturn {
  analyserNode: AnalyserNode | null;
  lipSyncData: { aa: number; ih: number; ou: number; ee: number; oh: number } | null;
  play: (blob: Blob) => Promise<void>;
  stop: () => void;
  isPlaying: boolean;
}

const MODEL_URL = "/headaudio/model-en-mixed.bin";
const WORKLET_URL = "/headaudio/headworklet.mjs";

// Dynamic import helper that works with webpack
async function importHeadAudio(): Promise<any> {
  const url = `${typeof window !== "undefined" ? window.location.origin : ""}/headaudio/headaudio.mjs`;
  const resp = await fetch(url);
  const text = await resp.text();
  // Evaluate the module code
  const blob = new Blob([text], { type: "application/javascript" });
  const blobUrl = URL.createObjectURL(blob);
  const mod = await import(/* webpackIgnore: true */ blobUrl);
  URL.revokeObjectURL(blobUrl);
  return mod;
}

export function useAvatarAudio(): UseAvatarAudioReturn {
  const audioCtxRef = useRef<AudioContext | null>(null);
  const sourceRef = useRef<AudioBufferSourceNode | null>(null);
  const analyserRef = useRef<AnalyserNode | null>(null);
  const headAudioRef = useRef<any>(null);
  const lipSyncRef = useRef<{ aa: number; ih: number; ou: number; ee: number; oh: number } | null>(null);
  const [isPlaying, setIsPlaying] = useState(false);
  const [analyserNode, setAnalyserNode] = useState<AnalyserNode | null>(null);
  const [lipSyncData, setLipSyncData] = useState<{ aa: number; ih: number; ou: number; ee: number; oh: number } | null>(null);
  const animFrameRef = useRef<number>(0);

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

  const ensureHeadAudio = useCallback(async (ctx: AudioContext) => {
    if (headAudioRef.current) return headAudioRef.current;

    try {
      const mod = await importHeadAudio();
      const HeadAudioNode = mod.HeadAudioNode;
      await ctx.audioWorklet.addModule(WORKLET_URL);

      const headaudio = new HeadAudioNode(ctx, {
        processorOptions: {},
        parameterData: {
          vadGateActiveDb: -40,
          vadGateInactiveDb: -60,
        },
      });

      const resp = await fetch(MODEL_URL);
      const buffer = await resp.arrayBuffer();
      await headaudio.loadModel(buffer);

      headaudio.onvalue = (key: string, value: number) => {
        const visemeMap: Record<string, string> = {
          viseme_aa: "aa",
          viseme_I: "ih",
          viseme_U: "ou",
          viseme_E: "ee",
          viseme_O: "oh",
        };
        const target = visemeMap[key];
        if (target && lipSyncRef.current) {
          (lipSyncRef.current as Record<string, number>)[target] = value;
        }
      };

      headAudioRef.current = headaudio;
      console.log("[AvatarAudio] HeadAudio ready");
      return headaudio;
    } catch (err) {
      console.error("[AvatarAudio] HeadAudio init failed:", err);
      return null;
    }
  }, []);

  const startLipSyncLoop = useCallback(() => {
    const update = () => {
      if (lipSyncRef.current) {
        setLipSyncData({ ...lipSyncRef.current });
      }
      animFrameRef.current = requestAnimationFrame(update);
    };
    animFrameRef.current = requestAnimationFrame(update);
  }, []);

  const stopLipSyncLoop = useCallback(() => {
    if (animFrameRef.current) {
      cancelAnimationFrame(animFrameRef.current);
    }
  }, []);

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

        // Init HeadAudio if not ready
        const headaudio = await ensureHeadAudio(ctx);

        // Reset lip sync values
        lipSyncRef.current = { aa: 0, ih: 0, ou: 0, ee: 0, oh: 0 };

        if (headaudio) {
          // Connect: source → HeadAudio (analysis) → destination (playback)
          source.connect(headaudio);
          headaudio.connect(ctx.destination);

          // Also connect analyser for fallback
          const analyser = getAnalyser();
          if (analyser) {
            source.connect(analyser);
            analyser.connect(ctx.destination);
          }

          startLipSyncLoop();
        } else {
          // Fallback: use AnalyserNode
          const analyser = getAnalyser();
          if (analyser) {
            source.connect(analyser);
            analyser.connect(ctx.destination);
          } else {
            source.connect(ctx.destination);
          }
        }

        source.onended = () => {
          setIsPlaying(false);
          sourceRef.current = null;
          lipSyncRef.current = null;
          stopLipSyncLoop();
          setLipSyncData(null);
        };

        sourceRef.current = source;
        setIsPlaying(true);
        source.start(0);
      } catch (e) {
        console.error("[AvatarAudio] Play error:", e);
        setIsPlaying(false);
      }
    },
    [getCtx, getAnalyser, ensureHeadAudio, startLipSyncLoop, stopLipSyncLoop],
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
    lipSyncRef.current = null;
    stopLipSyncLoop();
    setLipSyncData(null);
  }, [stopLipSyncLoop]);

  return { analyserNode, lipSyncData, play, stop, isPlaying };
}
