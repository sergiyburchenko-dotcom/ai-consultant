"use client";

import { useEffect, useState } from "react";
import { Trash2, Box, User, Plus } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { useSettingsStore } from "@/lib/store/settings";
import { useVRMAvatars, VRMAvatar } from "@/hooks/useVRMAvatars";
import { VRMUploader } from "./VRMUploader";
import { PhotoToVRM } from "./PhotoToVRM";
import { cn } from "@/lib/utils";

interface AvatarSelectorProps {
  className?: string;
}

interface Avatar2D {
  id: string;
  name: string;
  image_url: string;
  is_default: boolean;
}

export function AvatarSelector({ className }: AvatarSelectorProps) {
  const [avatars2D, setAvatars2D] = useState<Avatar2D[]>([]);
  const [showUploader, setShowUploader] = useState(false);
  const [vrmTab, setVrmTab] = useState<"upload" | "generate">("upload");
  const selectedAvatarId = useSettingsStore((s) => s.selectedAvatarId);
  const setSelectedAvatar = useSettingsStore((s) => s.setSelectedAvatar);
  const { vrms, loading, fetchVRMs, uploadVRM, deleteVRM } = useVRMAvatars();

  useEffect(() => {
    fetchVRMs();
    fetch("/avatar/api/v1/avatars/")
      .then((r) => r.json())
      .then((d) => setAvatars2D(d.avatars || []))
      .catch(() => {});
  }, [fetchVRMs]);

  const isVRMSelected = selectedAvatarId.startsWith("vrm:");

  return (
    <div className={cn("space-y-4", className)}>
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-medium">2D Аватари</h3>
      </div>
      <div className="grid grid-cols-3 gap-2">
        {avatars2D.map((avatar) => (
          <button
            key={avatar.id}
            onClick={() => setSelectedAvatar(avatar.id)}
            className={cn(
              "relative overflow-hidden rounded-lg border-2 transition-all",
              selectedAvatarId === avatar.id
                ? "border-blue-500 ring-2 ring-blue-500/20"
                : "border-gray-200 hover:border-gray-300 dark:border-gray-700",
            )}
          >
            <img
              src={avatar.image_url}
              alt={avatar.name}
              className="aspect-square w-full object-cover"
            />
            <p className="truncate px-1 py-0.5 text-xs">{avatar.name}</p>
          </button>
        ))}
      </div>

      <div className="flex items-center justify-between">
        <h3 className="text-sm font-medium">3D VRM Аватари</h3>
        <Button
          variant="ghost"
          size="sm"
          onClick={() => setShowUploader(!showUploader)}
        >
          <Plus className="mr-1 h-3 w-3" />
          Додати
        </Button>
      </div>

      {showUploader && (
        <div className="space-y-3">
          <div className="flex gap-1 rounded-lg bg-gray-100 p-1 dark:bg-gray-800">
            <button
              onClick={() => setVrmTab("upload")}
              className={cn(
                "flex-1 rounded-md px-3 py-1.5 text-xs font-medium transition-colors",
                vrmTab === "upload"
                  ? "bg-white shadow dark:bg-gray-700"
                  : "text-gray-600 dark:text-gray-400",
              )}
            >
              Завантажити .vrm
            </button>
            <button
              onClick={() => setVrmTab("generate")}
              className={cn(
                "flex-1 rounded-md px-3 py-1.5 text-xs font-medium transition-colors",
                vrmTab === "generate"
                  ? "bg-white shadow dark:bg-gray-700"
                  : "text-gray-600 dark:text-gray-400",
              )}
            >
              Згенерувати з фото
            </button>
          </div>

          {vrmTab === "upload" ? (
            <VRMUploader
              onUpload={async (name, file, desc) => {
                const result = await uploadVRM(name, file, desc);
                if (result) setShowUploader(false);
              }}
              loading={loading}
            />
          ) : (
            <PhotoToVRM
              onGenerated={() => {
                fetchVRMs();
                setShowUploader(false);
              }}
            />
          )}
        </div>
      )}

      {vrms.length === 0 && !showUploader && (
        <div className="rounded-lg border border-dashed p-4 text-center text-sm text-gray-500">
          <Box className="mx-auto mb-2 h-8 w-8 text-gray-400" />
          <p>Немає VRM аватарів</p>
          <p className="text-xs">Завантажте .vrm файл для створення 3D аватара</p>
        </div>
      )}

      {vrms.length > 0 && (
        <div className="grid grid-cols-2 gap-2">
          {vrms.map((vrm) => (
            <VRMCard
              key={vrm.id}
              vrm={vrm}
              selected={selectedAvatarId === `vrm:${vrm.id}`}
              onSelect={() => setSelectedAvatar(`vrm:${vrm.id}`)}
              onDelete={() => deleteVRM(vrm.id)}
            />
          ))}
        </div>
      )}
    </div>
  );
}

function VRMCard({
  vrm,
  selected,
  onSelect,
  onDelete,
}: {
  vrm: VRMAvatar;
  selected: boolean;
  onSelect: () => void;
  onDelete: () => void;
}) {
  return (
    <div
      className={cn(
        "relative overflow-hidden rounded-lg border-2 transition-all",
        selected
          ? "border-blue-500 ring-2 ring-blue-500/20"
          : "border-gray-200 hover:border-gray-300 dark:border-gray-700",
      )}
    >
      <button onClick={onSelect} className="w-full text-left p-3">
        <div className="flex items-center gap-2">
          <Box className="h-8 w-8 text-blue-500" />
          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-medium">{vrm.name}</p>
            <p className="text-xs text-gray-500">
              {(vrm.size_bytes / 1024 / 1024).toFixed(1)} MB
            </p>
          </div>
        </div>
      </button>
      <Button
        variant="ghost"
        size="icon"
        className="absolute right-1 top-1 h-6 w-6"
        onClick={(e) => {
          e.stopPropagation();
          if (confirm("Видалити цей VRM аватар?")) onDelete();
        }}
      >
        <Trash2 className="h-3 w-3 text-red-500" />
      </Button>
    </div>
  );
}
