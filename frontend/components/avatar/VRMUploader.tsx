"use client";

import { useCallback, useRef, useState } from "react";
import { Upload, X, FileBox } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { cn } from "@/lib/utils";

interface VRMUploaderProps {
  onUpload: (name: string, file: File, description?: string) => Promise<any>;
  loading?: boolean;
  className?: string;
}

export function VRMUploader({ onUpload, loading, className }: VRMUploaderProps) {
  const [dragOver, setDragOver] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const inputRef = useRef<HTMLInputElement>(null);

  const handleFile = useCallback((f: File) => {
    if (!f.name.toLowerCase().endsWith(".vrm")) return;
    setFile(f);
    if (!name) setName(f.name.replace(/\.vrm$/i, "").replace(/[_-]/g, " "));
  }, [name]);

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragOver(false);
      const f = e.dataTransfer.files[0];
      if (f) handleFile(f);
    },
    [handleFile],
  );

  const handleUpload = async () => {
    if (!file || !name.trim()) return;
    await onUpload(name.trim(), file, description || undefined);
    setFile(null);
    setName("");
    setDescription("");
  };

  return (
    <div className={cn("space-y-3", className)}>
      <div
        onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
        onDragLeave={() => setDragOver(false)}
        onDrop={handleDrop}
        onClick={() => inputRef.current?.click()}
        className={cn(
          "flex cursor-pointer flex-col items-center justify-center rounded-lg border-2 border-dashed p-6 transition-colors",
          dragOver
            ? "border-blue-500 bg-blue-50 dark:bg-blue-950"
            : "border-gray-300 hover:border-gray-400 dark:border-gray-700",
        )}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".vrm"
          className="hidden"
          onChange={(e) => {
            const f = e.target.files?.[0];
            if (f) handleFile(f);
          }}
        />
        {file ? (
          <div className="flex items-center gap-2 text-sm">
            <FileBox className="h-5 w-5 text-blue-500" />
            <span className="font-medium">{file.name}</span>
            <span className="text-gray-500">({(file.size / 1024 / 1024).toFixed(1)} MB)</span>
            <Button
              variant="ghost"
              size="icon"
              className="ml-2 h-5 w-5"
              onClick={(e) => { e.stopPropagation(); setFile(null); }}
            >
              <X className="h-3 w-3" />
            </Button>
          </div>
        ) : (
          <>
            <Upload className="mb-2 h-8 w-8 text-gray-400" />
            <p className="text-sm text-gray-600 dark:text-gray-400">
              Перетягніть .vrm файл або натисніть для вибору
            </p>
            <p className="mt-1 text-xs text-gray-500">Максимум 100MB</p>
          </>
        )}
      </div>

      {file && (
        <div className="space-y-2">
          <input
            type="text"
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Назва аватара"
            className="w-full rounded-md border px-3 py-1.5 text-sm dark:border-gray-700 dark:bg-gray-800"
          />
          <input
            type="text"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Опис (необов'язково)"
            className="w-full rounded-md border px-3 py-1.5 text-sm dark:border-gray-700 dark:bg-gray-800"
          />
          <Button
            onClick={handleUpload}
            disabled={!name.trim() || loading}
            className="w-full"
          >
            {loading ? "Завантаження..." : "Завантажити VRM"}
          </Button>
        </div>
      )}
    </div>
  );
}
