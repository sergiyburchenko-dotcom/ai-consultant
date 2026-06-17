"use client";

import { useEffect, useRef, useState } from "react";
import { Canvas, useThree, useFrame } from "@react-three/fiber";
import { OrbitControls, Environment } from "@react-three/drei";
import * as THREE from "three";
import { useAvatarAudio } from "@/hooks/useAvatarAudio";
import { useLipSync } from "@/hooks/useLipSync";
import { VRMAvatar } from "./VRMAvatar";
import type { VRM } from "@pixiv/three-vrm";

interface Avatar3DCanvasProps {
  vrmUrl: string;
  audioBlob?: Blob;
  isSpeaking?: boolean;
  muted: boolean;
}

export default function Avatar3DCanvas({
  vrmUrl,
  audioBlob,
  isSpeaking,
  muted,
}: Avatar3DCanvasProps) {
  return (
    <Canvas
      camera={{ position: [0, 1.3, -2.2], fov: 35 }}
      gl={{ antialias: true, alpha: true }}
      style={{ background: "transparent", width: "100%", height: "100%" }}
      onCreated={({ gl }) => {
        gl.setClearColor(0x000000, 0);
      }}
    >
      <Scene vrmUrl={vrmUrl} audioBlob={audioBlob} isSpeaking={isSpeaking} muted={muted} />
    </Canvas>
  );
}

function Scene({
  vrmUrl,
  audioBlob,
  isSpeaking,
  muted,
}: {
  vrmUrl: string;
  audioBlob?: Blob;
  isSpeaking?: boolean;
  muted: boolean;
}) {
  const { analyserNode, play, stop, isPlaying } = useAvatarAudio();
  const lipSyncData = useLipSync({ analyserNode, enabled: isPlaying });
  const controlsRef = useRef<any>(null);
  const { camera } = useThree();
  const vrmRef = useRef<VRM | null>(null);
  const cameraAdjusted = useRef(false);

  const handleLoaded = (vrm: VRM) => {
    vrmRef.current = vrm;
  };

  useFrame(() => {
    if (vrmRef.current && !cameraAdjusted.current) {
      cameraAdjusted.current = true;

      const box = new THREE.Box3().setFromObject(vrmRef.current.scene);
      const center = box.getCenter(new THREE.Vector3());
      const size = box.getSize(new THREE.Vector3());

      const targetY = center.y;
      const dist = Math.max(size.y * 1.5, 2.0);

      camera.position.set(0, targetY + 0.2, -dist);
      camera.lookAt(0, targetY, 0);

      if (controlsRef.current) {
        controlsRef.current.target.set(0, targetY, 0);
        controlsRef.current.update();
      }
    }
  });

  useEffect(() => {
    if (audioBlob && isSpeaking) {
      play(audioBlob);
    } else if (!isSpeaking) {
      stop();
    }
  }, [audioBlob, isSpeaking, play, stop]);

  useEffect(() => {
    if (analyserNode) {
      const ctx = analyserNode.context as AudioContext;
      const gain = ctx.createGain();
      gain.gain.value = muted ? 0 : 1;
      analyserNode.connect(gain);
      gain.connect(ctx.destination);
      return () => {
        try { analyserNode.disconnect(gain); } catch {}
        try { gain.disconnect(); } catch {}
      };
    }
  }, [analyserNode, muted]);

  useEffect(() => {
    cameraAdjusted.current = false;
  }, [vrmUrl]);

  return (
    <>
      <ambientLight intensity={0.7} />
      <directionalLight position={[1, 1, 1]} intensity={0.8} />
      <directionalLight position={[-1, 0.5, -1]} intensity={0.3} />

      <VRMAvatar url={vrmUrl} lipSyncData={lipSyncData} blink={true} onLoaded={handleLoaded} />

      <OrbitControls
        ref={controlsRef}
        target={[0, 1.0, 0]}
        enablePan={false}
        enableZoom={true}
        minDistance={1}
        maxDistance={4}
        minPolarAngle={Math.PI / 3}
        maxPolarAngle={Math.PI / 1.8}
      />

      <Environment preset="studio" />
    </>
  );
}
