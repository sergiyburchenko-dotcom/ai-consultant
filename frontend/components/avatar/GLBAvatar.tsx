"use client";

import { useEffect, useRef } from "react";
import { useFrame, useThree } from "@react-three/fiber";
import { GLTFLoader, GLTF } from "three/addons/loaders/GLTFLoader.js";
import * as THREE from "three";

interface GLBAvatarProps {
  url: string;
  lipSyncData?: { aa: number; ih: number; ou: number; ee: number; oh: number };
  onHeadPosition?: (y: number) => void;
}

export function GLBAvatar({ url, lipSyncData, onHeadPosition }: GLBAvatarProps) {
  const { scene, camera } = useThree();
  const groupRef = useRef<THREE.Group | null>(null);
  const cameraAdjustedRef = useRef(false);
  const morphMeshRef = useRef<THREE.Mesh | null>(null);
  const jawBoneRef = useRef<THREE.Bone | null>(null);
  const originalMorphRef = useRef<Map<string, number>>(new Map());
  const frameLogCountRef = useRef(0);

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
        const model = gltf.scene.clone(true);
        group.add(model);
        scene.add(group);
        groupRef.current = group;

        console.log("[GLBAvatar] Model loaded. Children:", model.children.length);

        group.traverse((obj) => {
          if (obj instanceof THREE.Mesh) {
            obj.frustumCulled = false;

            console.log("[GLBAvatar] Mesh:", obj.name,
              "verts:", obj.geometry.attributes.position?.count,
              "faces:", obj.geometry.index ? obj.geometry.index.count / 3 : "none",
              "material:", obj.material?.constructor?.name,
              "morphTargets:", !!obj.morphTargetDictionary);

            const mat = obj.material as THREE.MeshStandardMaterial;
            if (mat) {
              console.log("[GLBAvatar] Material:", {
                color: mat.color?.getHexString(),
                map: !!mat.map,
                side: mat.side,
                transparent: mat.transparent,
                opacity: mat.opacity,
              });

              if (mat.color) {
                const r = mat.color.r;
                const g = mat.color.g;
                const b = mat.color.b;
                if (r < 0.05 && g < 0.05 && b < 0.05) {
                  console.log("[GLBAvatar] Material is black! Forcing gray...");
                  mat.color.set(0.8, 0.8, 0.8);
                  mat.needsUpdate = true;
                }
              }

              mat.side = THREE.DoubleSide;
              mat.needsUpdate = true;
            }

            // RPM models: all meshes share same morphTargetDictionary, but only
            // Wolf3D_Head has actual vertex deltas for mouth shapes.
            // Select Wolf3D_Head explicitly for lip-sync.
            if (obj.name === "Wolf3D_Head" && obj.morphTargetDictionary) {
              morphMeshRef.current = obj;
              const allNames = Object.keys(obj.morphTargetDictionary);
              const mouthNames = allNames.filter(n => n.toLowerCase().includes("mouth") || n.toLowerCase().includes("jaw") || n.toLowerCase().includes("viseme"));
              console.log("[GLBAvatar] Selected Wolf3D_Head. Total:", allNames.length, "Mouth/Jaw/Viseme:", mouthNames.length);
              console.log("[GLBAvatar] Mouth targets:", mouthNames);
              console.log("[GLBAvatar] morphTargetInfluences length:", obj.morphTargetInfluences?.length);
              console.log("[GLBAvatar] morphTargetInfluences[0..5]:", obj.morphTargetInfluences?.slice(0, 5));
            } else if (obj.morphTargetDictionary && !morphMeshRef.current) {
              morphMeshRef.current = obj;
            }

            if (obj.morphTargetDictionary) {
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

        const box = new THREE.Box3().setFromObject(group);
        console.log("[GLBAvatar] Bounding box:", {
          min: { x: box.min.x.toFixed(3), y: box.min.y.toFixed(3), z: box.min.z.toFixed(3) },
          max: { x: box.max.x.toFixed(3), y: box.max.y.toFixed(3), z: box.max.z.toFixed(3) },
          size: { x: (box.max.x - box.min.x).toFixed(3), y: (box.max.y - box.min.y).toFixed(3), z: (box.max.z - box.min.z).toFixed(3) },
        });
      },
      (progress) => {
        if (progress.total > 0) {
          console.log("[GLBAvatar] Loading:", Math.round(progress.loaded / progress.total * 100) + "%");
        }
      },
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
    const min = box.min;
    const max = box.max;

    const modelHeight = max.y - min.y;
    const centerY = (min.y + max.y) / 2;

    // Head is in the top 20% of the model
    const headCenterY = max.y - modelHeight * 0.10;

    // Distance: enough to see head + shoulders
    const dist = modelHeight * 0.45;

    console.log("[GLBAvatar] Camera:", {
      headY: headCenterY.toFixed(3),
      dist: dist.toFixed(3),
      height: modelHeight.toFixed(3),
      min: min.y.toFixed(3),
      max: max.y.toFixed(3),
      centerY: centerY.toFixed(3),
    });

    if (onHeadPosition) onHeadPosition(headCenterY);

    // Position camera at head level, looking at head
    camera.position.set(0, headCenterY + modelHeight * 0.02, dist);
    camera.lookAt(0, headCenterY, 0);
    camera.updateProjectionMatrix();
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
          influences[idx] = THREE.MathUtils.lerp(influences[idx] || 0, mouthOpen, 0.5);
        } else if (lower.includes("mouth") && (lower.includes("wide") || lower.includes("stretch"))) {
          influences[idx] = THREE.MathUtils.lerp(influences[idx] || 0, mouthWide, 0.5);
        }
      }

      frameLogCountRef.current++;
      if (frameLogCountRef.current === 1) {
        const mouthTargets = Object.entries(dict).filter(([n]) => n.toLowerCase().includes("mouth") || n.toLowerCase().includes("jaw"));
        console.log("[GLBAvatar] Wolf3D_Head mouth/jaw morphs:", mouthTargets.map(([n, i]) => `${n}=${i}`));
        const mouthOpenIdx = dict["mouthOpen"];
        if (mouthOpenIdx !== undefined) {
          console.log("[GLBAvatar] mouthOpen index:", mouthOpenIdx, "influences.length:", influences.length, "current:", influences[mouthOpenIdx]);
        } else {
          console.log("[GLBAvatar] WARNING: 'mouthOpen' NOT in morphTargetDictionary! Available:", Object.keys(dict).slice(0, 20));
        }
      }
      if (lipSyncData && frameLogCountRef.current % 60 === 0) {
        const mouthOpenIdx = dict["mouthOpen"];
        console.log("[GLBAvatar] frame", frameLogCountRef.current, "mouthOpen:", mouthOpenIdx !== undefined ? influences[mouthOpenIdx]?.toFixed(3) : "NOT FOUND", "aa:", lipSyncData.aa?.toFixed(3));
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
