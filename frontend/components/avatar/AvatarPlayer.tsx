"use client";

import { useEffect, useRef, useState, useCallback } from "react";
import { Volume2, VolumeX, Maximize2, Loader2, Video } from "lucide-react";
import { useSettingsStore } from "@/lib/store/settings";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/Button";
import { avatarClient } from "@/lib/api/client";

interface AvatarPlayerProps {
  audioBlob?: Blob;
  isSpeaking?: boolean;
  className?: string;
}

export function AvatarPlayer({ audioBlob, isSpeaking, className }: AvatarPlayerProps) {
  const avatarEnabled = useSettingsStore((s) => s.avatarEnabled);
  const selectedAvatarId = useSettingsStore((s) => s.selectedAvatarId);
  const [muted, setMuted] = useState(false);
  const [loading, setLoading] = useState(false);
  const [frames, setFrames] = useState<string[]>([]);
  const [currentFrame, setCurrentFrame] = useState(0);
  const [avatarUrl, setAvatarUrl] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const animFrameRef = useRef<number | null>(null);

  // Fetch avatar image on mount
  useEffect(() => {
    if (!avatarEnabled) return;
    const fetchAvatar = async () => {
      try {
      const data = await avatarClient.get<{ avatars: Array<{ id: string; image_url: string }> }>("/api/v1/avatars/");
      if (data.avatars && data.avatars.length > 0) {
        const avatar = data.avatars.find((a) => a.id === selectedAvatarId) || data.avatars[0];
        setAvatarUrl(avatar.image_url);
      }
      } catch (e) {
        console.error("Failed to fetch avatar", e);
      }
    };
    fetchAvatar();
  }, [avatarEnabled, selectedAvatarId]);

  // Animate when audioBlob is provided
  const animate = useCallback(async (audio: Blob) => {
    if (!avatarEnabled || loading) return;
    setLoading(true);
    setError(null);
    try {
      const formData = new FormData();
      formData.append("audio", audio, "audio.wav");
      formData.append("avatar_id", selectedAvatarId);
      formData.append("fps", "15");
      formData.append("resolution", "256x256");
      formData.append("enhance_lipsync", "false");

      const resp = await fetch("/avatar/api/v1/animate/from-audio", {
        method: "POST",
        headers: {
          "X-Internal-Token": process.env.NEXT_PUBLIC_INTERNAL_TOKEN || "",
        },
        body: formData,
      });

      if (!resp.ok) {
        const err = await resp.json().catch(() => ({ detail: "Animation failed" }));
        throw new Error(err.detail || "Animation failed");
      }

      const result = await resp.json();
      if (result.preview_frames_base64 && result.preview_frames_base64.length > 0) {
        setFrames(result.preview_frames_base64);
        setCurrentFrame(0);
      }
    } catch (e: any) {
      console.error("Animation error", e);
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }, [avatarEnabled, selectedAvatarId, loading]);

  // Trigger animation when audioBlob changes
  useEffect(() => {
    if (audioBlob && isSpeaking) {
      animate(audioBlob);
    }
  }, [audioBlob, isSpeaking, animate]);

  // Animate frames
  useEffect(() => {
    if (frames.length <= 1) return;
    let idx = 0;
    const interval = setInterval(() => {
      idx = (idx + 1) % frames.length;
      setCurrentFrame(idx);
    }, 66); // ~15fps
    return () => clearInterval(interval);
  }, [frames]);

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

  const displaySrc = frames.length > 0
    ? `data:image/jpeg;base64,${frames[currentFrame]}`
    : avatarUrl;

  return (
    <div className={cn("relative h-full w-full overflow-hidden bg-black", className)}>
      {displaySrc ? (
        <img
          src={displaySrc}
          alt="Avatar"
          className="h-full w-full object-contain"
        />
      ) : (
        <div className="flex h-full items-center justify-center">
          {loading ? (
            <Loader2 className="h-8 w-8 animate-spin text-white" />
          ) : (
            <Video className="h-12 w-12 text-gray-500" />
          )}
        </div>
      )}

      {/* Status overlay */}
      <div className="absolute left-3 top-3 flex items-center gap-2 rounded-full bg-black/50 px-3 py-1 text-xs text-white">
        <div className={cn("h-2 w-2 rounded-full", isSpeaking ? "bg-green-500 animate-pulse" : "bg-gray-400")} />
        {loading ? "Animating..." : isSpeaking ? "Speaking" : "Ready"}
      </div>

      {/* Error */}
      {error && (
        <div className="absolute bottom-12 left-3 right-3 rounded bg-red-500/80 px-3 py-1 text-xs text-white">
          {error}
        </div>
      )}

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
          onClick={() => {}}
          className="bg-black/50 text-white hover:bg-black/70"
        >
          <Maximize2 className="h-4 w-4" />
        </Button>
      </div>
    </div>
  );
}
