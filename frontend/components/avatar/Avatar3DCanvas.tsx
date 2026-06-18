"use client";

import { useEffect, useRef } from "react";
import { Canvas } from "@react-three/fiber";
import { OrbitControls, Environment } from "@react-three/drei";
import { useAvatarAudio } from "@/hooks/useAvatarAudio";
import { GLBAvatar } from "./GLBAvatar";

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
      camera={{ position: [0, 0.65, -0.9], fov: 25 }}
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
  const { analyserNode, lipSyncData, play, stop, isPlaying } = useAvatarAudio();
  const gainRef = useRef<GainNode | null>(null);

  useEffect(() => {
    if (audioBlob && isSpeaking) {
      play(audioBlob);
    } else if (!isSpeaking) {
      stop();
    }
  }, [audioBlob, isSpeaking, play, stop]);

  useEffect(() => {
    if (!analyserNode) return;
    const ctx = analyserNode.context as AudioContext;

    if (!gainRef.current) {
      const gain = ctx.createGain();
      gain.gain.value = muted ? 0 : 1;
      analyserNode.connect(gain);
      gain.connect(ctx.destination);
      gainRef.current = gain;
    } else {
      gainRef.current.gain.value = muted ? 0 : 1;
    }
  }, [analyserNode, muted]);

  useEffect(() => {
    return () => {
      if (gainRef.current) {
        try { analyserNode?.disconnect(gainRef.current); } catch {}
        try { gainRef.current.disconnect(); } catch {}
        gainRef.current = null;
      }
    };
  }, []);

  return (
    <>
      <ambientLight intensity={0.7} />
      <directionalLight position={[1, 1, 1]} intensity={0.8} />
      <directionalLight position={[-1, 0.5, -1]} intensity={0.3} />

      <GLBAvatar url={vrmUrl} lipSyncData={lipSyncData || undefined} />

      <OrbitControls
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
