"use client";

import { useEffect, useRef, useState, useCallback, useMemo } from "react";
import { Canvas } from "@react-three/fiber";
import { OrbitControls, Environment } from "@react-three/drei";
import { VRMAvatar } from "./VRMAvatar";
import { useLipSync } from "@/hooks/useLipSync";
import { useAvatarAudio } from "@/hooks/useAvatarAudio";

interface Avatar3DProps {
  audioBlob?: Blob;
  isSpeaking?: boolean;
  className?: string;
}

export function Avatar3D({ audioBlob, isSpeaking, className }: Avatar3DProps) {
  const [vrmUrl, setVrmUrl] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const { analyserNode, play, stop, isPlaying } = useAvatarAudio();

  const lipSyncData = useLipSync({
    analyserNode,
    enabled: isPlaying,
  });

  useEffect(() => {
    const possibleUrls = [
      "/avatar/models/avatar.vrm",
      "/models/avatar.vrm",
      "/avatar.vrm",
    ];

    const tryLoad = async () => {
      for (const url of possibleUrls) {
        try {
          const resp = await fetch(url, { method: "HEAD" });
          if (resp.ok) {
            setVrmUrl(url);
            return;
          }
        } catch {}
      }
      setVrmUrl(null);
    };

    tryLoad();
  }, []);

  useEffect(() => {
    if (audioBlob && isSpeaking) {
      play(audioBlob);
    } else if (!isSpeaking) {
      stop();
    }
  }, [audioBlob, isSpeaking, play, stop]);

  if (error) {
    return (
      <div className={`flex h-full items-center justify-center bg-gray-900 ${className}`}>
        <div className="text-center text-white">
          <p className="text-sm text-red-400">VRM Error: {error}</p>
        </div>
      </div>
    );
  }

  if (!vrmUrl) {
    return (
      <div className={`flex h-full items-center justify-center bg-gray-900 ${className}`}>
        <div className="text-center text-white">
          <div className="mx-auto mb-4 h-32 w-32 rounded-full bg-gray-700 flex items-center justify-center">
            <span className="text-4xl">👤</span>
          </div>
          <p className="text-sm text-gray-400">No VRM model found</p>
          <p className="text-xs text-gray-500 mt-1">
            Place avatar.vrm in public/avatar/models/
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className={`h-full w-full ${className}`}>
      <Canvas
        camera={{ position: [0, 1.4, 2.5], fov: 40 }}
        gl={{ antialias: true, alpha: true }}
        style={{ background: "transparent" }}
      >
        <ambientLight intensity={0.7} />
        <directionalLight position={[1, 1, 1]} intensity={0.8} />
        <directionalLight position={[-1, 0.5, -1]} intensity={0.3} />

        <VRMAvatar
          url={vrmUrl}
          lipSyncData={lipSyncData}
          onLoaded={() => console.log("[Avatar3D] VRM loaded")}
          onError={(e) => setError(e.message)}
        />

        <OrbitControls
          enablePan={false}
          enableZoom={false}
          minPolarAngle={Math.PI / 4}
          maxPolarAngle={Math.PI / 2}
          minDistance={1.5}
          maxDistance={4}
        />

        <Environment preset="studio" />
      </Canvas>

      <div className="absolute left-3 top-3 flex items-center gap-2 rounded-full bg-black/50 px-3 py-1 text-xs text-white">
        <div className={`h-2 w-2 rounded-full ${isPlaying ? "bg-green-500 animate-pulse" : "bg-gray-400"}`} />
        <span>{isPlaying ? "Speaking" : "Ready"}</span>
      </div>
    </div>
  );
}
