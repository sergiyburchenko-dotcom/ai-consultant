"use client";

import { useEffect, useRef, useState } from "react";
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
      camera={{ position: [0, 1.5, 1.5], fov: 25 }}
      gl={{ antialias: true, alpha: true }}
      style={{ background: "#1a1a2e", width: "100%", height: "100%" }}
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
  const { analyserNode, lipSyncData, play, stop } = useAvatarAudio();
  const gainRef = useRef<GainNode | null>(null);
  const controlsRef = useRef<any>(null);
  const [headY, setHeadY] = useState(1.5);

  useEffect(() => {
    if (audioBlob && isSpeaking) {
      play(audioBlob, { skipPlayback: true });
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

  const handleHeadPosition = (y: number) => {
    setHeadY(y);
    if (controlsRef.current) {
      controlsRef.current.target.set(0, y, 0);
      controlsRef.current.update();
    }
  };

  return (
    <>
      <color attach="background" args={["#1a1a2e"]} />
      <ambientLight intensity={0.5} />
      <directionalLight position={[2, 3, 2]} intensity={1.2} color="#ffffff" />
      <directionalLight position={[-2, 1, -1]} intensity={0.5} color="#e0e0ff" />
      <pointLight position={[0, 2, 3]} intensity={0.6} color="#ffffff" />
      <hemisphereLight args={["#b1e1ff", "#1a1a2e", 0.4]} />

      <GLBAvatar
        url={vrmUrl}
        lipSyncData={lipSyncData || undefined}
        onHeadPosition={handleHeadPosition}
      />

      <OrbitControls
        ref={controlsRef}
        target={[0, headY, 0]}
        enablePan={false}
        enableZoom={true}
        minDistance={0.3}
        maxDistance={3}
        minPolarAngle={Math.PI / 6}
        maxPolarAngle={Math.PI / 1.5}
      />

      <Environment preset="studio" />
    </>
  );
}
