"use client";

import { useCallback, useEffect, useRef, useState } from "react";

interface VisemeValues {
  aa: number;
  E: number;
  I: number;
  O: number;
  U: number;
  PP: number;
  SS: number;
  TH: number;
  DD: number;
  FF: number;
  kk: number;
  nn: number;
  RR: number;
  CH: number;
  sil: number;
}

interface LipSyncOutput {
  aa: number;
  ih: number;
  ou: number;
  ee: number;
  oh: number;
}

interface UseHeadAudioLipSyncReturn {
  lipSyncData: LipSyncOutput | null;
  visemes: VisemeValues | null;
  ready: boolean;
  connect: (audioContext: AudioContext) => Promise<void>;
  disconnect: () => void;
}

const MODEL_URL = "/headaudio/model-en-mixed.bin";
const WORKLET_URL = "/headaudio/headworklet.mjs";

export function useHeadAudioLipSync(): UseHeadAudioLipSyncReturn {
  const [lipSyncData, setLipSyncData] = useState<LipSyncOutput | null>(null);
  const [visemes, setVisemes] = useState<VisemeValues | null>(null);
  const [ready, setReady] = useState(false);

  const audioContextRef = useRef<AudioContext | null>(null);
  const headAudioRef = useRef<any>(null);
  const animFrameRef = useRef<number>(0);
  const currentVisemesRef = useRef<VisemeValues>({
    aa: 0, E: 0, I: 0, O: 0, U: 0,
    PP: 0, SS: 0, TH: 0, DD: 0, FF: 0,
    kk: 0, nn: 0, RR: 0, CH: 0, sil: 1,
  });

  const connect = useCallback(async (audioContext: AudioContext) => {
    if (headAudioRef.current) return;

    try {
      // Import HeadAudio module (runtime, not webpack-resolved)
      const url = `${window.location.origin}/headaudio/headaudio.mjs`;
      const resp2 = await fetch(url);
      const text = await resp2.text();
      const blob = new Blob([text], { type: "application/javascript" });
      const blobUrl = URL.createObjectURL(blob);
      const mod = await import(/* webpackIgnore: true */ blobUrl);
      URL.revokeObjectURL(blobUrl);
      const { HeadAudioNode } = mod;

      // Register worklet processor
      await audioContext.audioWorklet.addModule(WORKLET_URL);

      // Create HeadAudio node
      const headaudio = new HeadAudioNode(audioContext, {
        processorOptions: {},
        parameterData: {
          vadGateActiveDb: -40,
          vadGateInactiveDb: -60,
        },
      });

      // Load model
      const resp = await fetch(MODEL_URL);
      const buffer = await resp.arrayBuffer();
      await headaudio.loadModel(buffer);

      // Set viseme callback
      headaudio.onvalue = (key: string, value: number) => {
        const vKey = key.replace("viseme_", "") as keyof VisemeValues;
        if (vKey in currentVisemesRef.current) {
          (currentVisemesRef.current as any)[vKey] = value;
        }
      };

      headAudioRef.current = headaudio;
      audioContextRef.current = audioContext;
      setReady(true);

      console.log("[HeadAudio] Connected and ready");
    } catch (err) {
      console.error("[HeadAudio] Connection failed:", err);
    }
  }, []);

  const disconnect = useCallback(() => {
    if (headAudioRef.current) {
      try {
        headAudioRef.current.disconnect();
      } catch {}
      headAudioRef.current = null;
    }
    if (animFrameRef.current) {
      cancelAnimationFrame(animFrameRef.current);
    }
    audioContextRef.current = null;
    setReady(false);
    setLipSyncData(null);
    setVisemes(null);
  }, []);

  // Animation loop: read visemes and convert to lipSyncData
  useEffect(() => {
    if (!ready) return;

    const update = () => {
      const v = currentVisemesRef.current;

      // Map Oculus visemes to simple lipSyncData format
      // GLBAvatar expects: aa, ih, ou, ee, oh
      const output: LipSyncOutput = {
        aa: v.aa,          // viseme_aa → open mouth
        ih: v.I,           // viseme_I → close front
        ou: v.U,           // viseme_U → close back
        ee: v.E,           // viseme_E → mid
        oh: v.O,           // viseme_O → mid back
      };

      setLipSyncData(output);
      setVisemes({ ...v });

      animFrameRef.current = requestAnimationFrame(update);
    };

    animFrameRef.current = requestAnimationFrame(update);

    return () => {
      if (animFrameRef.current) {
        cancelAnimationFrame(animFrameRef.current);
      }
    };
  }, [ready]);

  return { lipSyncData, visemes, ready, connect, disconnect };
}
