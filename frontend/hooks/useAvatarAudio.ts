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
      // If HeadAudio provides values, use them
      if (lipSyncRef.current && (lipSyncRef.current.aa > 0.01 || lipSyncRef.current.ih > 0.01)) {
        setLipSyncData({ ...lipSyncRef.current });
      } else if (analyserRef.current) {
        // Fallback: frequency analysis from AnalyserNode
        const analyser = analyserRef.current;
        const dataArray = new Uint8Array(analyser.frequencyBinCount);
        analyser.getByteFrequencyData(dataArray);

        // Simple frequency band mapping to mouth shapes
        const low = dataArray.slice(0, 8).reduce((a, b) => a + b, 0) / (8 * 255);
        const mid = dataArray.slice(8, 32).reduce((a, b) => a + b, 0) / (24 * 255);
        const high = dataArray.slice(32, 64).reduce((a, b) => a + b, 0) / (32 * 255);

        const aa = Math.min(1, low * 2.5);
        const oh = Math.min(1, mid * 2.0);
        const ee = Math.min(1, high * 3.0);

        if (aa > 0.05 || oh > 0.05 || ee > 0.05) {
          setLipSyncData({ aa, ih: ee * 0.5, ou: oh * 0.6, ee, oh });
        } else {
          setLipSyncData(null);
        }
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

        // Get analyser for fallback lip-sync
        const analyser = getAnalyser();

        if (headaudio) {
          // HeadAudio is analysis-only (no audio output)
          // Connect: source → HeadAudio (viseme detection)
          source.connect(headaudio);
        }

        // Always start lip-sync loop (HeadAudio or fallback frequency analysis)
        startLipSyncLoop();

        // Audio playback: source → analyser → (Avatar3DCanvas handles gain→destination)
        // The analyser also provides fallback lip-sync via frequency analysis
        if (analyser) {
          source.connect(analyser);
          // Don't connect to destination here — Avatar3DCanvas does it via gain node
        } else {
          source.connect(ctx.destination);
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
