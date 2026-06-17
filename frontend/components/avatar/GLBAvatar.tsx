"use client";

import { useEffect, useRef } from "react";
import { useFrame, useThree } from "@react-three/fiber";
import { GLTFLoader, GLTF } from "three/addons/loaders/GLTFLoader.js";
import * as THREE from "three";

interface GLBAvatarProps {
  url: string;
  lipSyncData?: { aa: number; ih: number; ou: number; ee: number; oh: number };
}

export function GLBAvatar({ url, lipSyncData }: GLBAvatarProps) {
  const { scene, camera } = useThree();
  const groupRef = useRef<THREE.Group | null>(null);
  const cameraAdjustedRef = useRef(false);
  const morphMeshRef = useRef<THREE.Mesh | null>(null);
  const jawBoneRef = useRef<THREE.Bone | null>(null);
  const originalMorphRef = useRef<Map<string, number>>(new Map());

  useEffect(() => {
    let cancelled = false;
    cameraAdjustedRef.current = false;
    morphMeshRef.current = null;
    jawBoneRef.current = null;

    const loader = new GLTFLoader();

    loader.load(
      url,
      (gltf: GLTF) => {
        if (cancelled) return;

        const group = new THREE.Group();
        group.add(gltf.scene.clone(true));
        scene.add(group);
        groupRef.current = group;

        group.traverse((obj) => {
          if (obj instanceof THREE.Mesh) {
            obj.frustumCulled = false;

            if (!morphMeshRef.current && obj.morphTargetDictionary) {
              morphMeshRef.current = obj;

              obj.traverse(() => {});

              const dict = obj.morphTargetDictionary;
              for (const name of Object.keys(dict)) {
                originalMorphRef.current.set(name, 0);
              }
            }
          }

          if (obj instanceof THREE.Bone) {
            const name = obj.name.toLowerCase();
            if (name.includes("jaw") || name.includes("mouth") || name.includes("chin")) {
              jawBoneRef.current = obj;
            }
          }
        });
      },
      undefined,
      (error) => {
        console.error("[GLBAvatar] Load error:", error);
      },
    );

    return () => {
      cancelled = true;
      if (groupRef.current) {
        scene.remove(groupRef.current);
        groupRef.current = null;
      }
    };
  }, [url, scene]);

  useFrame(() => {
    if (!groupRef.current || cameraAdjustedRef.current) return;
    cameraAdjustedRef.current = true;

    const box = new THREE.Box3().setFromObject(groupRef.current);
    const center = box.getCenter(new THREE.Vector3());
    const size = box.getSize(new THREE.Vector3());

    const targetY = center.y;
    const dist = Math.max(size.y * 1.5, 2.0);

    camera.position.set(0, targetY + 0.2, -dist);
    camera.lookAt(0, targetY, 0);
  });

  useFrame(() => {
    const mesh = morphMeshRef.current;
    if (mesh && mesh.morphTargetInfluences && mesh.morphTargetDictionary) {
      const dict = mesh.morphTargetDictionary;
      const influences = mesh.morphTargetInfluences;

      const mouthOpen = lipSyncData
        ? Math.min(1, (lipSyncData.aa + lipSyncData.ou) * 0.8)
        : 0;
      const mouthWide = lipSyncData ? Math.min(1, lipSyncData.ee * 0.6) : 0;

      for (const [name, idx] of Object.entries(dict)) {
        const lower = name.toLowerCase();
        if (lower.includes("mouth") && lower.includes("open")) {
          influences[idx] = THREE.MathUtils.lerp(influences[idx] || 0, mouthOpen, 0.3);
        } else if (lower.includes("mouth") && (lower.includes("wide") || lower.includes("stretch"))) {
          influences[idx] = THREE.MathUtils.lerp(influences[idx] || 0, mouthWide, 0.3);
        }
      }
    }

    if (jawBoneRef.current && lipSyncData) {
      const jawOpen = Math.min(1, (lipSyncData.aa + lipSyncData.ou) * 0.5);
      jawBoneRef.current.rotation.x = THREE.MathUtils.lerp(
        jawBoneRef.current.rotation.x,
        -jawOpen * 0.3,
        0.3,
      );
    }
  });

  return null;
}
