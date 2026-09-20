"use client";

import { useEffect, useRef, useState, useCallback, Suspense } from "react";
import dynamic from "next/dynamic";
import {
  Volume2,
  VolumeX,
  Maximize2,
  Video,
  Wifi,
  Radio,
} from "lucide-react";
import { useSettingsStore } from "@/lib/store/settings";
import { useAvatarStream } from "@/hooks/useAvatarStream";
import { useWebRTC } from "@/hooks/useWebRTC";
import { useMediasoup } from "@/hooks/useMediasoup";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/Button";

const Avatar3DCanvas = dynamic(() => import("./Avatar3DCanvas"), {
  ssr: false,
  loading: () => (
    <div className="flex h-full items-center justify-center bg-gray-900">
      <div className="text-center">
        <div className="mx-auto mb-2 h-20 w-20 rounded-full bg-gray-700 animate-pulse" />
        <p className="text-sm text-gray-400">Loading 3D model...</p>
      </div>
    </div>
  ),
});

interface AvatarPlayerProps {
  audioBlob?: Blob;
  isSpeaking?: boolean;
  className?: string;
}

export function AvatarPlayer({
  audioBlob,
  isSpeaking,
  className,
}: AvatarPlayerProps) {
  const avatarEnabled = useSettingsStore((s) => s.avatarEnabled);
  const selectedAvatarId = useSettingsStore((s) => s.selectedAvatarId);
  const [muted, setMuted] = useState(false);
  const [loading, setLoading] = useState(false);
  const [frames, setFrames] = useState<string[]>([]);
  const [currentFrame, setCurrentFrame] = useState(0);
  const [avatarUrl, setAvatarUrl] = useState<string | null>(null);
  const [vrmUrl, setVrmUrl] = useState<string | null>(null);
  const [avatarMode, setAvatarMode] = useState<"3d" | "2d" | "checking">(
    "checking",
  );

  const canvasRef = useRef<HTMLCanvasElement>(null);
  const frameQueueRef = useRef<string[]>([]);
  const animFrameRef = useRef<number>(0);
  const fpsRef = useRef(25);

  const onFrameRef = useRef<(b64: string) => void>(() => {});
  const onDoneRef = useRef<() => void>(() => {});
  const restAnimatingRef = useRef(false);

  const webrtc = useWebRTC({
    avatarId: avatarMode === "2d" ? selectedAvatarId : undefined,
    enabled: false,
  });

  const mediasoup = useMediasoup({
    roomId: "avatar-room",
    enabled: avatarEnabled && avatarMode === "2d",
  });

  const wsStream = useAvatarStream({
    onFrame: (jpegBase64) => {
      onFrameRef.current(jpegBase64);
    },
    onDone: () => {
      onDoneRef.current();
    },
    onError: (err) => {
      console.warn("[AvatarPlayer] WS error:", err);
    },
    enabled: avatarEnabled && avatarMode === "2d",
  });

  const wsActive = wsStream.connected;
  const webrtcActive = webrtc.state === "connected";
  const mediasoupActive = mediasoup.state === "connected";

  const broadcasterConnectedRef = useRef(false);
  const mediasoupSessionIdRef = useRef<string | null>(null);

  useEffect(() => {
    return () => {
      if (mediasoupSessionIdRef.current) {
        const sid = mediasoupSessionIdRef.current;
        mediasoupSessionIdRef.current = null;
        fetch(`/avatar/api/v1/mediasoup/disconnect?session_id=${sid}`, {
          method: "POST",
          headers: { "X-Internal-Token": process.env.NEXT_PUBLIC_INTERNAL_TOKEN || "" },
        }).catch(() => {});
      }
    };
  }, []);

  useEffect(() => {
    if (!mediasoupActive || broadcasterConnectedRef.current) return;
    broadcasterConnectedRef.current = true;
    const sessionId = `session-${Date.now()}`;
    mediasoupSessionIdRef.current = sessionId;
    console.log("[Mediasoup] Connecting broadcaster...");
    fetch("/avatar/api/v1/mediasoup/connect", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Internal-Token": process.env.NEXT_PUBLIC_INTERNAL_TOKEN || "",
      },
      body: JSON.stringify({
        session_id: sessionId,
        room_id: "avatar-room",
        width: 256,
        height: 256,
        fps: 25,
      }),
    })
      .then((r) => r.json())
      .then((data) => console.log("[Mediasoup] Broadcaster connected:", data))
      .catch((err) => {
        console.error("[Mediasoup] Broadcaster connect failed:", err);
        broadcasterConnectedRef.current = false;
      });
  }, [mediasoupActive]);

  onFrameRef.current = (b64: string) => {
    frameQueueRef.current.push(b64);
  };

  onDoneRef.current = () => {
    setTimeout(() => {
      if (frameQueueRef.current.length === 0) {
        setLoading(false);
      }
    }, 500);
  };

  useEffect(() => {
    if (!avatarEnabled) return;

    const isVRM = selectedAvatarId.startsWith("vrm:");

    if (isVRM) {
      const vrmId = selectedAvatarId.replace("vrm:", "");
      setVrmUrl(`/avatar/api/v1/avatars/vrm/${vrmId}/file`);
      setAvatarMode("3d");
      return;
    }

    const fetchAvatar = async () => {
      try {
        const data = await fetch("/avatar/api/v1/avatars/").then((r) =>
          r.json(),
        );
        if (data.avatars && data.avatars.length > 0) {
          const avatar =
            data.avatars.find((a: any) => a.id === selectedAvatarId) ||
            data.avatars[0];
          setAvatarUrl(avatar.image_url + "?v=" + Date.now());
        }
      } catch (e) {
        console.error("Failed to fetch avatar", e);
      }
    };
    fetchAvatar();
    setAvatarMode("2d");
  }, [avatarEnabled, selectedAvatarId]);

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
            "X-Internal-Token":
              process.env.NEXT_PUBLIC_INTERNAL_TOKEN || "",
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

  useEffect(() => {
    if (avatarMode !== "2d") return;
    if (audioBlob && isSpeaking) {
      if (wsActive) {
        // WS path: audio → server → frames → mediasoup (if active) or WS frames
        setLoading(true);
        frameQueueRef.current = [];
        wsStream.animate(audioBlob).then((ok) => {
          if (!ok) {
            setLoading(false);
            if (!restAnimatingRef.current) {
              restAnimatingRef.current = true;
              animateRest(audioBlob).finally(() => {
                restAnimatingRef.current = false;
              });
            }
          }
        });
      } else if (!restAnimatingRef.current) {
        // Fallback: REST animation (2D only)
        restAnimatingRef.current = true;
        animateRest(audioBlob).finally(() => {
          restAnimatingRef.current = false;
        });
      }
    }
  }, [audioBlob, isSpeaking, wsActive, avatarMode, animateRest]);

  useEffect(() => {
    if (frames.length <= 1) return;
    let idx = 0;
    const interval = setInterval(() => {
      idx = (idx + 1) % frames.length;
      setCurrentFrame(idx);
    }, 66);
    return () => clearInterval(interval);
  }, [frames]);

  useEffect(() => {
    if (avatarMode !== "2d") return;
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    let lastDrawTime = 0;
    const intervalMs = 1000 / fpsRef.current;

    const drawLoop = (time: number) => {
      if (
        frameQueueRef.current.length > 0 &&
        time - lastDrawTime >= intervalMs
      ) {
        const b64 = frameQueueRef.current.shift()!;
        lastDrawTime = time;

        const img = new Image();
        img.onload = () => {
          if (canvas.width !== img.width || canvas.height !== img.height) {
            canvas.width = img.width;
            canvas.height = img.height;
          }
          ctx.drawImage(img, 0, 0);
        };
        img.src = `data:image/jpeg;base64,${b64}`;
      }
      animFrameRef.current = requestAnimationFrame(drawLoop);
    };

    animFrameRef.current = requestAnimationFrame(drawLoop);
    return () => cancelAnimationFrame(animFrameRef.current);
  }, [wsActive, avatarMode]);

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

  if (avatarMode === "checking") {
    return (
      <div
        className={cn(
          "flex h-full items-center justify-center bg-gray-100 dark:bg-gray-800",
          className,
        )}
      >
        <div className="text-center">
          <div className="mx-auto mb-2 h-20 w-20 rounded-full bg-gray-200 dark:bg-gray-700 animate-pulse" />
          <p className="text-sm text-gray-500">Loading avatar...</p>
        </div>
      </div>
    );
  }

  if (avatarMode === "3d") {
    return (
      <div
        data-avatar-3d-container
        className={cn(
          "relative h-full w-full overflow-hidden bg-gray-900",
          className,
        )}
      >
        <Suspense
          fallback={
            <div className="flex h-full items-center justify-center">
              <div className="text-center">
                <div className="mx-auto mb-2 h-20 w-20 rounded-full bg-gray-700 animate-pulse" />
                <p className="text-sm text-gray-400">Loading 3D model...</p>
              </div>
            </div>
          }
        >
          <Avatar3DCanvas vrmUrl={vrmUrl!} audioBlob={audioBlob} isSpeaking={isSpeaking} muted={muted} />
        </Suspense>

        <div className="absolute bottom-3 right-3 flex items-center gap-1 z-10">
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
            onClick={() => {
              const el = document.querySelector("[data-avatar-3d-container]");
              if (el) {
                if (document.fullscreenElement) {
                  document.exitFullscreen();
                } else {
                  (el as HTMLElement).requestFullscreen();
                }
              }
            }}
            className="bg-black/50 text-white hover:bg-black/70"
          >
            <Maximize2 className="h-4 w-4" />
          </Button>
        </div>
      </div>
    );
  }

  const displaySrc =
    frames.length > 0
      ? `data:image/jpeg;base64,${frames[currentFrame]}`
      : avatarUrl;

  const isAnimating = loading || wsStream.streaming;

  return (
    <div
      data-avatar-container
      className={cn(
        "relative h-full w-full overflow-hidden bg-black",
        className,
      )}
    >
      {displaySrc ? (
        <img
          src={displaySrc}
          alt="Avatar"
          className="h-full w-full object-contain"
        />
      ) : (
        <div className="flex h-full items-center justify-center">
          <Video className="h-12 w-12 text-gray-500" />
        </div>
      )}

      {mediasoupActive && (
        <video
          ref={mediasoup.bindVideoElement}
          autoPlay
          playsInline
          muted
          className="absolute inset-0 h-full w-full object-contain"
        />
      )}

      {webrtcActive && !mediasoupActive && (
        <video
          ref={webrtc.bindVideoElement}
          autoPlay
          playsInline
          muted
          className={cn(
            "absolute inset-0 h-full w-full object-contain",
            isAnimating ? "block" : "hidden",
          )}
        />
      )}

      {wsActive && !webrtcActive && !mediasoupActive && (
        <canvas
          ref={canvasRef}
          className={cn(
            "absolute inset-0 h-full w-full object-contain",
            isAnimating ? "block" : "hidden",
          )}
        />
      )}

      <div className="absolute left-3 top-3 flex items-center gap-2 rounded-full bg-black/50 px-3 py-1 text-xs text-white">
        {mediasoupActive ? (
          <>
            <Radio className="h-3 w-3 text-purple-400" />
            <span>mediasoup</span>
          </>
        ) : webrtcActive ? (
          <>
            <Radio className="h-3 w-3 text-blue-400" />
            <span>WebRTC</span>
          </>
        ) : wsActive ? (
          <>
            <Wifi className="h-3 w-3 text-green-400" />
            <span>WebSocket</span>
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
              {isAnimating
                ? "Animating..."
                : isSpeaking
                  ? "Speaking"
                  : "Ready"}
            </span>
          </>
        )}
      </div>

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
          onClick={() => {
            const el = document.querySelector("[data-avatar-container]");
            if (el) {
              if (document.fullscreenElement) {
                document.exitFullscreen();
              } else {
                (el as HTMLElement).requestFullscreen();
              }
            }
          }}
          className="bg-black/50 text-white hover:bg-black/70"
        >
          <Maximize2 className="h-4 w-4" />
        </Button>
      </div>
    </div>
  );
}
