"use client";

import { useCallback, useRef, useState } from "react";

interface PlayOptions {
  skipPlayback?: boolean;
}

interface UseAvatarAudioReturn {
  analyserNode: AnalyserNode | null;
  lipSyncData: { aa: number; ih: number; ou: number; ee: number; oh: number } | null;
  play: (blob: Blob, options?: PlayOptions) => Promise<void>;
  stop: () => void;
  isPlaying: boolean;
}

const MODEL_URL = "/headaudio/model-en-mixed.bin";
const WORKLET_URL = "/headaudio/headworklet.mjs";

// Dynamic import helper that works with webpack
// headaudio.mjs has relative imports (./parameters.mjs etc.) that break from blob URLs
// Fix: replace relative paths with absolute URLs before creating blob
async function importHeadAudio(): Promise<any> {
  const baseUrl = typeof window !== "undefined" ? window.location.origin : "";
  const resp = await fetch(`${baseUrl}/headaudio/headaudio.mjs`);
  let text = await resp.text();
  // Rewrite relative imports to absolute URLs
  text = text.replace(/from\s+["']\.\/([\w.-]+\.mjs)["']/g, `from "${baseUrl}/headaudio/$1"`);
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
  const lipSyncFrameCountRef = useRef(0);
  const lastDebugLogRef = useRef(0);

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
      const HeadAudioNode = mod.HeadAudio || mod.HeadAudioNode;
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
    lipSyncFrameCountRef.current = 0;
    const update = () => {
      lipSyncFrameCountRef.current++;
      const frame = lipSyncFrameCountRef.current;

      if (frame === 1) {
        console.log("[AvatarAudio] Lip-sync loop started. HeadAudio:", !!headAudioRef.current, "Analyser:", !!analyserRef.current);
      }

      // HeadAudio viseme path
      if (lipSyncRef.current && (lipSyncRef.current.aa > 0.01 || lipSyncRef.current.ih > 0.01)) {
        setLipSyncData({ ...lipSyncRef.current });
      } else if (analyserRef.current) {
        const analyser = analyserRef.current;
        const dataArray = new Uint8Array(analyser.frequencyBinCount);
        analyser.getByteFrequencyData(dataArray);

        // Energy analysis
        const peak = Math.max(...dataArray) / 255;
        const rms = Math.sqrt(dataArray.reduce((s, v) => s + v * v, 0) / dataArray.length) / 255;

        // Band energy ratios for mouth shape variation
        const low = dataArray.slice(0, 8).reduce((a, b) => a + b, 0) / (8 * 255);
        const mid = dataArray.slice(8, 32).reduce((a, b) => a + b, 0) / (24 * 255);
        const high = dataArray.slice(32, 64).reduce((a, b) => a + b, 0) / (32 * 255);

        // Use peak energy for mouth opening (0-1 range naturally)
        const energy = Math.min(1, peak * 1.2);
        // Use band ratios for mouth shape: low-heavy=round, high-wide=stretch
        const bandTotal = low + mid + high + 0.001;
        const lowRatio = low / bandTotal;
        const highRatio = high / bandTotal;

        const aa = energy;
        const oh = energy * lowRatio * 2.0;
        const ee = energy * highRatio * 3.0;

        if (frame % 30 === 0) {
          console.log("[AvatarAudio] Freq:", { peak: peak.toFixed(3), rms: rms.toFixed(3), energy: energy.toFixed(3), aa: aa.toFixed(3), oh: oh.toFixed(3), ee: ee.toFixed(3) });
        }

        if (peak > 0.03) {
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
    async (blob: Blob, options?: PlayOptions) => {
      try {
        console.log("[AvatarAudio] play() called, skipPlayback:", options?.skipPlayback ?? false, "blob size:", blob.size);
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

        const headaudio = await ensureHeadAudio(ctx);

        lipSyncRef.current = { aa: 0, ih: 0, ou: 0, ee: 0, oh: 0 };

        if (headaudio) {
          source.connect(headaudio);
        }

        startLipSyncLoop();

        if (options?.skipPlayback) {
          // Lip-sync analysis only — no audio output
          // Store analyser in ref for fallback frequency loop, but don't expose via state
          const analysisAnalyser = ctx.createAnalyser();
          analysisAnalyser.fftSize = 256;
          analysisAnalyser.smoothingTimeConstant = 0.5;
          analyserRef.current = analysisAnalyser;
          source.connect(analysisAnalyser);
        } else {
          // Normal mode: audio playback + lip-sync
          const analyser = getAnalyser();
          if (analyser) {
            source.connect(analyser);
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
