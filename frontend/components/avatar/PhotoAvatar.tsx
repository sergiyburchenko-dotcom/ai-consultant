"use client";

import { useEffect, useRef, useMemo } from "react";
import { useFrame, useThree, useLoader } from "@react-three/fiber";
import * as THREE from "three";

interface PhotoAvatarProps {
  photoUrl: string;
  analyserNode?: AnalyserNode | null;
  isSpeaking?: boolean;
}

export function PhotoAvatar({ photoUrl, analyserNode, isSpeaking }: PhotoAvatarProps) {
  const meshRef = useRef<THREE.Mesh>(null);
  const { camera } = useThree();

  const texture = useLoader(THREE.TextureLoader, photoUrl);

  const material = useMemo(() => {
    const tex = texture.clone();
    tex.colorSpace = THREE.SRGBColorSpace;
    return new THREE.MeshBasicMaterial({
      map: tex,
      transparent: true,
      side: THREE.DoubleSide,
      depthWrite: false,
    });
  }, [texture]);

  const amplitudeRef = useRef(0);
  const breathRef = useRef(0);

  useFrame((_, delta) => {
    const mesh = meshRef.current;
    if (!mesh) return;

    mesh.quaternion.copy(camera.quaternion);

    breathRef.current += delta * 1.5;
    const breathScale = 1 + Math.sin(breathRef.current) * 0.008;
    mesh.scale.set(breathScale, breathScale, 1);

    if (analyserNode && isSpeaking) {
      const dataArray = new Uint8Array(analyserNode.frequencyBinCount);
      analyserNode.getByteFrequencyData(dataArray);

      let sum = 0;
      for (let i = 0; i < dataArray.length; i++) {
        sum += dataArray[i];
      }
      const avg = sum / dataArray.length / 255;
      amplitudeRef.current = amplitudeRef.current * 0.8 + avg * 0.2;

      const mouthOpen = Math.min(1, amplitudeRef.current * 4);
      const tilt = Math.sin(Date.now() * 0.003) * 0.02 * mouthOpen;
      mesh.rotation.z = tilt;

      const bounce = mouthOpen * 0.02;
      mesh.position.y = bounce;
    } else {
      amplitudeRef.current *= 0.9;
      mesh.rotation.z *= 0.95;
      mesh.position.y *= 0.95;
    }
  });

  return (
    <mesh ref={meshRef} material={material}>
      <planeGeometry args={[1.2, 1.5]} />
    </mesh>
  );
}
