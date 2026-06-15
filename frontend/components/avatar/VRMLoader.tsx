"use client";

import { useEffect, useRef } from "react";
import { useFrame, useThree } from "@react-three/fiber";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { VRMLoaderPlugin, VRM, VRMUtils } from "@pixiv/three-vrm";
import * as THREE from "three";

interface VRMLoaderProps {
  vrmUrl: string;
  audioBlob?: Blob;
  isSpeaking?: boolean;
}

export function VRMLoader({ vrmUrl, audioBlob, isSpeaking }: VRMLoaderProps) {
  const { scene } = useThree();
  const vrmRef = useRef<VRM | null>(null);
  const analyserRef = useRef<AnalyserNode | null>(null);
  const audioCtxRef = useRef<AudioContext | null>(null);
  const sourceRef = useRef<AudioBufferSourceNode | null>(null);
  const weightsRef = useRef({ aa: 0, ih: 0, ou: 0, ee: 0, oh: 0 });
  const blinkTimerRef = useRef(0);
  const nextBlinkRef = useRef(3 + Math.random() * 4);
  const isBlinkingRef = useRef(false);
  const prevAmplitudeRef = useRef(0);

  useEffect(() => {
    let cancelled = false;

    const loader = new GLTFLoader();
    loader.register((parser) => new VRMLoaderPlugin(parser));

    loader.load(
      vrmUrl,
      (gltf) => {
        if (cancelled) return;
        const vrm = gltf.userData.vrm as VRM | undefined;
        if (!vrm) return;

        VRMUtils.removeUnnecessaryVertices(gltf.scene);
        VRMUtils.combineSkeletons(gltf.scene);

        vrm.scene.traverse((obj) => {
          if (obj instanceof THREE.Mesh) {
            obj.frustumCulled = false;
          }
        });

        scene.add(vrm.scene);
        vrmRef.current = vrm;
      },
      undefined,
      (e) => console.error("[VRM] Load error:", e),
    );

    return () => {
      cancelled = true;
      if (vrmRef.current) {
        scene.remove(vrmRef.current.scene);
        vrmRef.current = null;
      }
    };
  }, [vrmUrl, scene]);

  useEffect(() => {
    if (!audioBlob || !isSpeaking) return;

    const start = async () => {
      try {
        const AudioCtx =
          (window as any).AudioContext || (window as any).webkitAudioContext;
        if (!audioCtxRef.current || audioCtxRef.current.state === "closed") {
          audioCtxRef.current = new AudioCtx();
        }
        const ctx = audioCtxRef.current;
        if (!ctx) return;
        if (ctx.state === "suspended") await ctx.resume();

        if (sourceRef.current) {
          try { sourceRef.current.stop(); } catch {}
          sourceRef.current.disconnect();
        }

        const analyser = ctx.createAnalyser();
        analyser.fftSize = 256;
        analyser.smoothingTimeConstant = 0.5;
        analyserRef.current = analyser;

        const arrayBuf = await audioBlob.arrayBuffer();
        const audioBuffer = await ctx.decodeAudioData(arrayBuf);
        const source = ctx.createBufferSource();
        source.buffer = audioBuffer;
        source.connect(analyser);
        analyser.connect(ctx.destination);
        source.onended = () => {
          analyserRef.current = null;
          sourceRef.current = null;
        };
        sourceRef.current = source;
        source.start(0);
      } catch (e) {
        console.error("[VRM] Audio error:", e);
      }
    };

    start();
  }, [audioBlob, isSpeaking]);

  useFrame((_: any, delta: number) => {
    const vrm = vrmRef.current;
    if (!vrm) return;

    const em = vrm.expressionManager;
    if (!em) return;

    const targets = { aa: 0, ih: 0, ou: 0, ee: 0, oh: 0 };

    const analyser = analyserRef.current;
    if (analyser) {
      const bufferLength = analyser.frequencyBinCount;
      const dataArray = new Uint8Array(bufferLength);
      analyser.getByteFrequencyData(dataArray);

      const binCount = dataArray.length;
      let lowSum = 0, lowCount = 0;
      let midSum = 0, midCount = 0;
      let highSum = 0, highCount = 0;

      for (let i = 0; i < binCount; i++) {
        const val = dataArray[i] / 255;
        const freqRatio = i / binCount;
        if (freqRatio < 0.1) { lowSum += val; lowCount++; }
        else if (freqRatio < 0.3) { midSum += val; midCount++; }
        else { highSum += val; highCount++; }
      }

      const lowEnergy = lowCount > 0 ? lowSum / lowCount : 0;
      const midEnergy = midCount > 0 ? midSum / midCount : 0;
      const highEnergy = highCount > 0 ? highSum / highCount : 0;

      const totalAmplitude = lowEnergy * 0.4 + midEnergy * 0.4 + highEnergy * 0.2;
      const amplitudeDelta = Math.abs(totalAmplitude - prevAmplitudeRef.current);
      prevAmplitudeRef.current = totalAmplitude;

      const speaking = totalAmplitude > 0.05;
      const intensity = speaking ? Math.min(1, totalAmplitude * 3) : 0;

      if (speaking) {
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
    }

    const w = weightsRef.current;
    const decay = analyser ? 0.85 : 0.7;
    w.aa = w.aa * decay + targets.aa * (1 - decay);
    w.ih = w.ih * decay + targets.ih * (1 - decay);
    w.ou = w.ou * decay + targets.ou * (1 - decay);
    w.ee = w.ee * decay + targets.ee * (1 - decay);
    w.oh = w.oh * decay + targets.oh * (1 - decay);

    const t = 0.01;
    if (w.aa < t) w.aa = 0;
    if (w.ih < t) w.ih = 0;
    if (w.ou < t) w.ou = 0;
    if (w.ee < t) w.ee = 0;
    if (w.oh < t) w.oh = 0;

    em.setValue("aa", Math.min(1, w.aa));
    em.setValue("ih", Math.min(1, w.ih));
    em.setValue("ou", Math.min(1, w.ou));
    em.setValue("ee", Math.min(1, w.ee));
    em.setValue("oh", Math.min(1, w.oh));

    blinkTimerRef.current += delta;
    if (!isBlinkingRef.current && blinkTimerRef.current >= nextBlinkRef.current) {
      isBlinkingRef.current = true;
      blinkTimerRef.current = 0;
    }
    if (isBlinkingRef.current) {
      const bt = blinkTimerRef.current;
      const blinkWeight = bt < 0.1 ? bt / 0.1 : bt < 0.2 ? 1 - (bt - 0.1) / 0.1 : 0;
      em.setValue("blink", blinkWeight);
      if (bt >= 0.2) {
        isBlinkingRef.current = false;
        nextBlinkRef.current = 2 + Math.random() * 5;
      }
    }

    vrm.update(delta);
  });

  return null;
}
