"use client";

import { useEffect, useRef } from "react";
import { useFrame, useThree } from "@react-three/fiber";
import { GLTFLoader, GLTF } from "three/addons/loaders/GLTFLoader.js";
import { VRMLoaderPlugin, VRM, VRMUtils } from "@pixiv/three-vrm";
import * as THREE from "three";

interface VRMAvatarProps {
  url: string;
  lipSyncData?: { aa: number; ih: number; ou: number; ee: number; oh: number };
  blink?: boolean;
  onLoaded?: (vrm: VRM) => void;
  onError?: (error: Error) => void;
}

export function VRMAvatar({
  url,
  lipSyncData,
  blink = true,
  onLoaded,
  onError,
}: VRMAvatarProps) {
  const { scene, camera } = useThree();
  const vrmRef = useRef<VRM | null>(null);
  const blinkTimerRef = useRef(0);
  const nextBlinkRef = useRef(3 + Math.random() * 4);
  const isBlinkingRef = useRef(false);
  const cameraAdjustedRef = useRef(false);
  const onLoadedRef = useRef(onLoaded);
  const onErrorRef = useRef(onError);
  onLoadedRef.current = onLoaded;
  onErrorRef.current = onError;

  useEffect(() => {
    let cancelled = false;
    cameraAdjustedRef.current = false;

    const loader = new GLTFLoader();
    loader.register((parser) => new VRMLoaderPlugin(parser));

    loader.load(
      url,
      (gltf: GLTF) => {
        if (cancelled) return;

        const vrm = gltf.userData.vrm as VRM;
        if (!vrm) {
          onErrorRef.current?.(new Error("Failed to load VRM model"));
          return;
        }

        VRMUtils.removeUnnecessaryVertices(gltf.scene);
        VRMUtils.combineSkeletons(gltf.scene);

        vrm.scene.traverse((obj) => {
          if (obj instanceof THREE.Mesh) {
            obj.frustumCulled = false;
          }
        });

        scene.add(vrm.scene);
        vrmRef.current = vrm;
        onLoadedRef.current?.(vrm);
      },
      undefined,
      (error) => {
        if (!cancelled) {
          onErrorRef.current?.(error instanceof Error ? error : new Error(String(error)));
        }
      },
    );

    return () => {
      cancelled = true;
      if (vrmRef.current) {
        scene.remove(vrmRef.current.scene);
        vrmRef.current = null;
      }
    };
  }, [url, scene]);

  useFrame((_, delta) => {
    const vrm = vrmRef.current;
    if (!vrm) return;

    if (!cameraAdjustedRef.current) {
      cameraAdjustedRef.current = true;

      const box = new THREE.Box3().setFromObject(vrm.scene);
      const center = box.getCenter(new THREE.Vector3());
      const size = box.getSize(new THREE.Vector3());

      const targetY = center.y;
      const dist = Math.max(size.y * 1.5, 2.0);

      camera.position.set(0, targetY + 0.2, -dist);
      camera.lookAt(0, targetY, 0);
    }

    const em = vrm.expressionManager;
    if (!em) return;

    if (lipSyncData) {
      em.setValue("aa", lipSyncData.aa);
      em.setValue("ih", lipSyncData.ih);
      em.setValue("ou", lipSyncData.ou);
      em.setValue("ee", lipSyncData.ee);
      em.setValue("oh", lipSyncData.oh);
    } else {
      em.setValue("aa", 0);
      em.setValue("ih", 0);
      em.setValue("ou", 0);
      em.setValue("ee", 0);
      em.setValue("oh", 0);
    }

    if (blink) {
      blinkTimerRef.current += delta;
      if (!isBlinkingRef.current && blinkTimerRef.current >= nextBlinkRef.current) {
        isBlinkingRef.current = true;
        blinkTimerRef.current = 0;
      }
      if (isBlinkingRef.current) {
        const t = blinkTimerRef.current;
        const blinkWeight = t < 0.1 ? t / 0.1 : t < 0.2 ? 1 - (t - 0.1) / 0.1 : 0;
        em.setValue("blink", blinkWeight);
        if (t >= 0.2) {
          isBlinkingRef.current = false;
          nextBlinkRef.current = 2 + Math.random() * 5;
        }
      }
    }

    vrm.update(delta);
  });

  return null;
}
