"use client";

import { useEffect, useRef, useState } from "react";
import { Volume2, VolumeX, Maximize2, Loader2 } from "lucide-react";
import { useWebRTC } from "@/hooks/useWebRTC";
import { useSettingsStore } from "@/lib/store/settings";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/Button";

interface AvatarPlayerProps {
  audioBlob?: Blob;
  isSpeaking?: boolean;
  className?: string;
}

export function AvatarPlayer({ audioBlob, isSpeaking, className }: AvatarPlayerProps) {
  const avatarEnabled = useSettingsStore((s) => s.avatarEnabled);
  const selectedAvatarId = useSettingsStore((s) => s.selectedAvatarId);
  const [muted, setMuted] = useState(false);

  const videoRef = useRef<HTMLVideoElement | null>(null);

  const { state, error } = useWebRTC({
    avatarId: selectedAvatarId,
    enabled: avatarEnabled,
    onError: (e) => console.error("WebRTC error", e),
  });

  // Play avatar video when speaking
  useEffect(() => {
    if (videoRef.current) {
      if (isSpeaking) {
        videoRef.current.play().catch(() => undefined);
      } else {
        videoRef.current.pause();
      }
    }
  }, [isSpeaking]);

  if (!avatarEnabled) {
    return (
      <div className={cn("flex h-full items-center justify-center bg-gray-100 dark:bg-gray-800", className)}>
        <div className="text-center">
          <div className="mx-auto mb-2 h-20 w-20 rounded-full bg-gray-200 dark:bg-gray-700" />
          <p className="text-sm text-gray-500">Avatar disabled</p>
        </div>
      </div>
    );
  }

  if (state === "connecting" || state === "new") {
    return (
      <div className={cn("flex h-full items-center justify-center bg-gray-100 dark:bg-gray-800", className)}>
        <div className="text-center">
          <Loader2 className="mx-auto mb-2 h-8 w-8 animate-spin text-primary-500" />
          <p className="text-sm text-gray-500">Connecting...</p>
        </div>
      </div>
    );
  }

  if (state === "failed" || error) {
    return (
      <div className={cn("flex h-full items-center justify-center bg-gray-100 dark:bg-gray-800", className)}>
        <div className="text-center">
          <p className="text-sm text-red-500">{error || "Connection failed"}</p>
        </div>
      </div>
    );
  }

  return (
    <div className={cn("relative h-full w-full overflow-hidden bg-black", className)}>
      <video
        ref={videoRef}
        autoPlay
        playsInline
        muted={muted}
        className="h-full w-full object-cover"
      />

      {/* Status overlay */}
      <div className="absolute left-3 top-3 flex items-center gap-2 rounded-full bg-black/50 px-3 py-1 text-xs text-white">
        <div className={cn("h-2 w-2 rounded-full", isSpeaking ? "bg-green-500 animate-pulse" : "bg-gray-400")} />
        {isSpeaking ? "Speaking" : "Ready"}
      </div>

      {/* Controls */}
      <div className="absolute bottom-3 right-3 flex items-center gap-1">
        <Button
          variant="ghost"
          size="icon"
          onClick={() => setMuted((m) => !m)}
          className="bg-black/50 text-white hover:bg-black/70"
        >
          {muted ? <VolumeX className="h-4 w-4" /> : <Volume2 className="h-4 w-4" />}
        </Button>
        <Button
          variant="ghost"
          size="icon"
          onClick={() => videoRef.current?.requestFullscreen?.()}
          className="bg-black/50 text-white hover:bg-black/70"
        >
          <Maximize2 className="h-4 w-4" />
        </Button>
      </div>
    </div>
  );
}
