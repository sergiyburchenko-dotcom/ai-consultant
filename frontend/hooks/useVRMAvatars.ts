"use client";

import { useState, useCallback } from "react";

export interface VRMAvatar {
  id: string;
  name: string;
  description?: string;
  filename: string;
  size_bytes: number;
  created_at?: string;
  preview_url?: string;
}

interface UseVRMAvatarsReturn {
  vrms: VRMAvatar[];
  loading: boolean;
  error: string | null;
  fetchVRMs: () => Promise<void>;
  uploadVRM: (name: string, file: File, description?: string) => Promise<VRMAvatar | null>;
  deleteVRM: (id: string) => Promise<boolean>;
}

const TOKEN = process.env.NEXT_PUBLIC_INTERNAL_TOKEN || "";

export function useVRMAvatars(): UseVRMAvatarsReturn {
  const [vrms, setVrms] = useState<VRMAvatar[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchVRMs = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const resp = await fetch("/avatar/api/v1/avatars/vrm/list");
      if (!resp.ok) throw new Error(`Failed to fetch VRMs: ${resp.status}`);
      const data = await resp.json();
      setVrms(data.avatars || []);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }, []);

  const uploadVRM = useCallback(
    async (name: string, file: File, description?: string): Promise<VRMAvatar | null> => {
      setLoading(true);
      setError(null);
      try {
        const formData = new FormData();
        formData.append("name", name);
        formData.append("file", file);
        if (description) formData.append("description", description);

        const resp = await fetch("/avatar/api/v1/avatars/vrm/upload", {
          method: "POST",
          headers: { "X-Internal-Token": TOKEN },
          body: formData,
        });

        if (!resp.ok) {
          const err = await resp.json().catch(() => ({ detail: "Upload failed" }));
          throw new Error(err.detail || `Upload failed: ${resp.status}`);
        }

        const result = await resp.json();
        setVrms((prev) => [result, ...prev]);
        return result;
      } catch (e: any) {
        setError(e.message);
        return null;
      } finally {
        setLoading(false);
      }
    },
    [],
  );

  const deleteVRM = useCallback(
    async (id: string): Promise<boolean> => {
      try {
        const resp = await fetch(`/avatar/api/v1/avatars/vrm/${id}`, {
          method: "DELETE",
          headers: { "X-Internal-Token": TOKEN },
        });
        if (!resp.ok && resp.status !== 204) {
          throw new Error(`Delete failed: ${resp.status}`);
        }
        setVrms((prev) => prev.filter((v) => v.id !== id));
        return true;
      } catch (e: any) {
        setError(e.message);
        return false;
      }
    },
    [],
  );

  return { vrms, loading, error, fetchVRMs, uploadVRM, deleteVRM };
}
