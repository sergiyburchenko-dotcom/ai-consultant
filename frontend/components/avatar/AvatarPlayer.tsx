"use client";

import { useEffect, useRef, useState, useCallback } from "react";
import { Volume2, VolumeX, Maximize2, Loader2, Video, Wifi } from "lucide-react";
import { useSettingsStore } from "@/lib/store/settings";
import { useWebRtc } from "@/hooks/useWebRtc";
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
  const [loading, setLoading] = useState(false);
  const [frames, setFrames] = useState<string[]>([]);
  const [currentFrame, setCurrentFrame] = useState(0);
  const [avatarUrl, setAvatarUrl] = useState<string | null>(null);

  const videoRef = useRef<HTMLVideoElement | null>(null);

  // WebRTC hook
  const {
    sessionId,
    connectionState,
    remoteStream,
    error: webrtcError,
    connect: webrtcConnect,
    disconnect: webrtcDisconnect,
  } = useWebRtc({
    onRemoteStream: (stream) => {
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
      }
    },
  });

  const webrtcActive = connectionState === "connected" && remoteStream !== null;

  // Fetch avatar image on mount
  useEffect(() => {
    if (!avatarEnabled) return;
    const fetchAvatar = async () => {
      try {
        const data = await fetch("/avatar/api/v1/avatars/").then((r) => r.json());
        if (data.avatars && data.avatars.length > 0) {
          const avatar =
            data.avatars.find((a: any) => a.id === selectedAvatarId) ||
            data.avatars[0];
          setAvatarUrl(avatar.image_url);
        }
      } catch (e) {
        console.error("Failed to fetch avatar", e);
      }
    };
    fetchAvatar();
  }, [avatarEnabled, selectedAvatarId]);

  // Connect WebRTC when avatar is enabled
  useEffect(() => {
    if (!avatarEnabled) return;

    const connectWebRtc = async () => {
      try {
        await webrtcConnect(selectedAvatarId);
      } catch (e) {
        console.error("[WebRTC] Failed to connect:", e);
      }
    };

    const timer = setTimeout(connectWebRtc, 1000);
    return () => {
      clearTimeout(timer);
      webrtcDisconnect();
    };
  }, [avatarEnabled, selectedAvatarId]);

  // REST animation fallback
  const animateRest = useCallback(
    async (audio: Blob) => {
      setLoading(true);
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
          const err = await resp.json().catch(() => ({
            detail: "Animation failed",
          }));
          throw new Error(err.detail || "Animation failed");
        }

        const result = await resp.json();
        if (
          result.preview_frames_base64 &&
          result.preview_frames_base64.length > 0
        ) {
          setFrames(result.preview_frames_base64);
          setCurrentFrame(0);
        }
      } catch (e: any) {
        console.error("REST animation error", e);
      } finally {
        setLoading(false);
      }
    },
    [selectedAvatarId],
  );

  // WebRTC animation
  const animateWebRtc = useCallback(
    async (audio: Blob) => {
      if (!sessionId) return false;

      try {
        const reader = new FileReader();
        const base64 = await new Promise<string>((resolve) => {
          reader.onloadend = () => {
            const result = reader.result as string;
            resolve(result.split(",")[1] || result);
          };
          reader.readAsDataURL(audio);
        });

        const resp = await fetch(
          `/avatar/api/v1/webrtc/sessions/${sessionId}/animate`,
          {
            method: "POST",
            headers: {
              "Content-Type": "application/json",
              "X-Internal-Token": process.env.NEXT_PUBLIC_INTERNAL_TOKEN || "",
            },
            body: JSON.stringify({
              audio_base64: base64,
              fps: 15,
              resolution: "256x256",
            }),
          },
        );

        return resp.ok;
      } catch (e) {
        console.warn("[WebRTC] Animate error:", e);
        return false;
      }
    },
    [sessionId],
  );

  // Trigger animation when audioBlob changes
  useEffect(() => {
    if (audioBlob && isSpeaking) {
      if (webrtcActive) {
        animateWebRtc(audioBlob).then((ok) => {
          if (!ok) animateRest(audioBlob);
        });
      } else {
        animateRest(audioBlob);
      }
    }
  }, [audioBlob, isSpeaking, webrtcActive, animateWebRtc, animateRest]);

  // Animate frames (REST fallback)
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
      <div
        className={cn(
          "flex h-full items-center justify-center bg-gray-100 dark:bg-gray-800",
          className,
        )}
      >
        <div className="text-center">
          <div className="mx-auto mb-2 h-20 w-20 rounded-full bg-gray-200 dark:bg-gray-700" />
          <p className="text-sm text-gray-500">Avatar disabled</p>
        </div>
      </div>
    );
  }

  const displaySrc =
    frames.length > 0
      ? `data:image/jpeg;base64,${frames[currentFrame]}`
      : avatarUrl;

  return (
    <div
      className={cn(
        "relative h-full w-full overflow-hidden bg-black",
        className,
      )}
    >
      {/* WebRTC video */}
      <video
        ref={videoRef}
        autoPlay
        playsInline
        muted={muted}
        className={cn(
          "h-full w-full object-contain",
          webrtcActive ? "block" : "hidden",
        )}
      />

      {/* REST fallback */}
      {!webrtcActive &&
        (displaySrc ? (
          <img
            src={displaySrc}
            alt="Avatar"
            className="h-full w-full object-contain"
          />
        ) : (
          <div className="flex h-full items-center justify-center">
            {loading || connectionState === "connecting" ? (
              <Loader2 className="h-8 w-8 animate-spin text-white" />
            ) : (
              <Video className="h-12 w-12 text-gray-500" />
            )}
          </div>
        ))}

      {/* Status overlay */}
      <div className="absolute left-3 top-3 flex items-center gap-2 rounded-full bg-black/50 px-3 py-1 text-xs text-white">
        {webrtcActive ? (
          <>
            <Wifi className="h-3 w-3 text-green-400" />
            <span>WebRTC</span>
          </>
        ) : (
          <>
            <div
              className={cn(
                "h-2 w-2 rounded-full",
                isSpeaking ? "bg-green-500 animate-pulse" : "bg-gray-400",
              )}
            />
            <span>
              {loading
                ? "Animating..."
                : isSpeaking
                  ? "Speaking"
                  : "Ready"}
            </span>
          </>
        )}
      </div>

      {/* WebRTC error */}
      {webrtcError && (
        <div className="absolute top-10 left-3 right-3 rounded bg-yellow-500/80 px-3 py-1 text-xs text-white">
          WebRTC: {webrtcError} (REST fallback)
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
          {muted ? (
            <VolumeX className="h-4 w-4" />
          ) : (
            <Volume2 className="h-4 w-4" />
          )}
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
