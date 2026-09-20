"use client";

import { useCallback, useRef, useState } from "react";
import { Camera, Loader2, CheckCircle, AlertCircle } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { cn } from "@/lib/utils";

interface PhotoToVRMProps {
  onGenerated?: () => void;
  className?: string;
}

type GenerationStatus = "idle" | "uploading" | "triosr" | "blender" | "completed" | "failed";

export function PhotoToVRM({ onGenerated, className }: PhotoToVRMProps) {
  const [photo, setPhoto] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [name, setName] = useState("");
  const [status, setStatus] = useState<GenerationStatus>("idle");
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const handleFile = useCallback((f: File) => {
    if (!f.type.startsWith("image/")) return;
    setPhoto(f);
    setPreview(URL.createObjectURL(f));
    if (!name) setName(f.name.replace(/\.[^.]+$/, "").replace(/[_-]/g, " "));
  }, [name]);

  const handleGenerate = async () => {
    if (!photo || !name.trim()) return;

    setStatus("uploading");
    setProgress(5);
    setError(null);

    try {
      const formData = new FormData();
      formData.append("photo", photo);
      formData.append("name", name.trim());
      formData.append("mc_resolution", "256");
      formData.append("bake_texture", "true");
      formData.append("texture_resolution", "512");

      // Poll progress
      const pollInterval = setInterval(async () => {
        try {
          const resp = await fetch(`/vrm-gen/jobs/current`);
          if (resp.ok) {
            const job = await resp.json();
            setProgress(job.progress || 0);
            if (job.step === "triosr") setStatus("triosr");
            else if (job.step === "blender") setStatus("blender");
          }
        } catch {}
      }, 2000);

      const resp = await fetch("/vrm-gen/generate", {
        method: "POST",
        body: formData,
      });

      clearInterval(pollInterval);

      if (!resp.ok) {
        const err = await resp.json().catch(() => ({ detail: "Generation failed" }));
        throw new Error(err.detail || `Failed: ${resp.status}`);
      }

      const result = await resp.json();
      setStatus("completed");
      setProgress(100);
      onGenerated?.();
    } catch (e: any) {
      setStatus("failed");
      setError(e.message);
    }
  };

  const isProcessing = status === "uploading" || status === "triosr" || status === "blender";

  return (
    <div className={cn("space-y-3", className)}>
      <div
        onClick={() => !isProcessing && inputRef.current?.click()}
        className={cn(
          "flex cursor-pointer flex-col items-center justify-center rounded-lg border-2 border-dashed p-6 transition-colors",
          isProcessing
            ? "cursor-wait border-blue-300 bg-blue-50 dark:bg-blue-950"
            : "border-gray-300 hover:border-gray-400 dark:border-gray-700",
        )}
      >
        <input
          ref={inputRef}
          type="file"
          accept="image/*"
          className="hidden"
          onChange={(e) => {
            const f = e.target.files?.[0];
            if (f) handleFile(f);
          }}
        />

        {preview ? (
          <img src={preview} alt="Preview" className="mb-2 h-32 rounded object-contain" />
        ) : (
          <Camera className="mb-2 h-8 w-8 text-gray-400" />
        )}

        <p className="text-sm text-gray-600 dark:text-gray-400">
          {isProcessing ? "Генерація..." : "Завантажте фото для створення 3D аватара"}
        </p>
      </div>

      {photo && !isProcessing && status !== "completed" && (
        <div className="space-y-2">
          <input
            type="text"
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Назва аватара"
            className="w-full rounded-md border px-3 py-1.5 text-sm dark:border-gray-700 dark:bg-gray-800"
          />
          <Button onClick={handleGenerate} disabled={!name.trim()} className="w-full">
            Генерувати VRM з фото
          </Button>
        </div>
      )}

      {isProcessing && (
        <div className="space-y-2">
          <div className="flex items-center gap-2 text-sm">
            <Loader2 className="h-4 w-4 animate-spin text-blue-500" />
            <span>
              {status === "triosr" && "TripoSR: генерація 3D мешу..."}
              {status === "blender" && "Blender: конвертація в VRM..."}
              {status === "uploading" && "Завантаження фото..."}
            </span>
          </div>
          <div className="h-2 w-full rounded-full bg-gray-200 dark:bg-gray-700">
            <div
              className="h-2 rounded-full bg-blue-500 transition-all"
              style={{ width: `${progress}%` }}
            />
          </div>
          <p className="text-xs text-gray-500">{progress}%</p>
        </div>
      )}

      {status === "completed" && (
        <div className="flex items-center gap-2 rounded-lg bg-green-50 p-3 text-sm text-green-700 dark:bg-green-950 dark:text-green-300">
          <CheckCircle className="h-4 w-4" />
          <span>VRM аватар створено! Він з'явився у списку 3D аватарів.</span>
        </div>
      )}

      {error && (
        <div className="flex items-center gap-2 rounded-lg bg-red-50 p-3 text-sm text-red-700 dark:bg-red-950 dark:text-red-300">
          <AlertCircle className="h-4 w-4" />
          <span>{error}</span>
        </div>
      )}
    </div>
  );
}
