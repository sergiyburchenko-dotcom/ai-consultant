"use client";

import { useCallback, useEffect, useRef, useState } from "react";

interface VisemeData {
  aa: number;
  ih: number;
  ou: number;
  ee: number;
  oh: number;
}

interface UseLipSyncOptions {
  analyserNode?: AnalyserNode | null;
  enabled?: boolean;
}

export function useLipSync({ analyserNode, enabled = true }: UseLipSyncOptions) {
  const [visemes, setVisemes] = useState<VisemeData>({
    aa: 0,
    ih: 0,
    ou: 0,
    ee: 0,
    oh: 0,
  });

  const weightsRef = useRef<VisemeData>({ aa: 0, ih: 0, ou: 0, ee: 0, oh: 0 });
  const rafRef = useRef<number>(0);
  const prevAmplitudeRef = useRef(0);

  const analyze = useCallback(() => {
    if (!analyserNode || !enabled) {
      setVisemes({ aa: 0, ih: 0, ou: 0, ee: 0, oh: 0 });
      return;
    }

    const bufferLength = analyserNode.frequencyBinCount;
    const dataArray = new Uint8Array(bufferLength);
    analyserNode.getByteFrequencyData(dataArray);

    const binCount = dataArray.length;

    let lowSum = 0;
    let lowCount = 0;
    let midSum = 0;
    let midCount = 0;
    let highSum = 0;
    let highCount = 0;

    for (let i = 0; i < binCount; i++) {
      const val = dataArray[i] / 255;
      const freqRatio = i / binCount;

      if (freqRatio < 0.1) {
        lowSum += val;
        lowCount++;
      } else if (freqRatio < 0.3) {
        midSum += val;
        midCount++;
      } else {
        highSum += val;
        highCount++;
      }
    }

    const lowEnergy = lowCount > 0 ? lowSum / lowCount : 0;
    const midEnergy = midCount > 0 ? midSum / midCount : 0;
    const highEnergy = highCount > 0 ? highSum / highCount : 0;

    const totalAmplitude = lowEnergy * 0.4 + midEnergy * 0.4 + highEnergy * 0.2;
    const amplitudeDelta = Math.abs(totalAmplitude - prevAmplitudeRef.current);
    prevAmplitudeRef.current = totalAmplitude;

    const isSpeaking = totalAmplitude > 0.05;
    const intensity = isSpeaking ? Math.min(1, totalAmplitude * 3) : 0;

    const targets: VisemeData = { aa: 0, ih: 0, ou: 0, ee: 0, oh: 0 };

    if (isSpeaking) {
      const dominant = Math.max(lowEnergy, midEnergy, highEnergy);

      if (dominant === lowEnergy && lowEnergy > 0.1) {
        targets.aa = intensity * 0.9;
        targets.oh = intensity * 0.5;
      } else if (dominant === midEnergy && midEnergy > 0.1) {
        targets.ee = intensity * 0.7;
        targets.ih = intensity * 0.6;
      } else if (dominant === highEnergy && highEnergy > 0.1) {
        targets.ih = intensity * 0.8;
        targets.ee = intensity * 0.5;
      }

      if (amplitudeDelta > 0.15) {
        targets.ou = intensity * 0.6;
      }
    }

    const speed = isSpeaking ? 12 : 8;
    const decay = isSpeaking ? 0.85 : 0.7;

    const w = weightsRef.current;
    w.aa = w.aa * decay + targets.aa * (1 - decay);
    w.ih = w.ih * decay + targets.ih * (1 - decay);
    w.ou = w.ou * decay + targets.ou * (1 - decay);
    w.ee = w.ee * decay + targets.ee * (1 - decay);
    w.oh = w.oh * decay + targets.oh * (1 - decay);

    const minThreshold = 0.01;
    if (w.aa < minThreshold) w.aa = 0;
    if (w.ih < minThreshold) w.ih = 0;
    if (w.ou < minThreshold) w.ou = 0;
    if (w.ee < minThreshold) w.ee = 0;
    if (w.oh < minThreshold) w.oh = 0;

    setVisemes({
      aa: Math.min(1, w.aa),
      ih: Math.min(1, w.ih),
      ou: Math.min(1, w.ou),
      ee: Math.min(1, w.ee),
      oh: Math.min(1, w.oh),
    });

    rafRef.current = requestAnimationFrame(analyze);
  }, [analyserNode, enabled]);

  useEffect(() => {
    if (analyserNode && enabled) {
      rafRef.current = requestAnimationFrame(analyze);
    }
    return () => {
      cancelAnimationFrame(rafRef.current);
    };
  }, [analyserNode, enabled, analyze]);

  return visemes;
}
