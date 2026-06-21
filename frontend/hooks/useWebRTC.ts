"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { avatarApi } from "@/lib/api/avatar";

export type WebRTCState =
  | "idle"
  | "connecting"
  | "connected"
  | "failed"
  | "disconnected";

interface UseWebRTCOpts {
  avatarId?: string;
  enabled?: boolean;
  onVideoFrame?: (frame: VideoFrame) => void;
}

export function useWebRTC(opts: UseWebRTCOpts = {}) {
  const { avatarId, enabled = true } = opts;

  const [state, setState] = useState<WebRTCState>("idle");
  const [videoTrack, setVideoTrack] = useState<MediaStreamTrack | null>(null);
  const [error, setError] = useState<string | null>(null);

  const pcRef = useRef<RTCPeerConnection | null>(null);
  const sessionIdRef = useRef<string | null>(null);
  const videoElementRef = useRef<HTMLVideoElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);

  const cleanup = useCallback(() => {
    if (pcRef.current) {
      pcRef.current.close();
      pcRef.current = null;
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
    setVideoTrack(null);
    sessionIdRef.current = null;
    setState("idle");
  }, []);

  const init = useCallback(async () => {
    if (!enabled) return;

    try {
      setState("connecting");
      setError(null);

      // 1. Create server-side peer session
      const session = await avatarApi.createSession(avatarId);
      sessionIdRef.current = session.session_id;

      // 2. Create RTCPeerConnection with ICE servers from server
      const iceServers = session.ice_servers || [
        { urls: "stun:stun.l.google.com:19302" },
      ];

      const pc = new RTCPeerConnection({ iceServers });
      pcRef.current = pc;

      // Tell Chrome we want to receive video (creates m=video transceiver in offer)
      pc.addTransceiver("video", { direction: "recvonly" });

      // 3. Handle incoming video track from server
      const remoteStream = new MediaStream();
      streamRef.current = remoteStream;

      pc.ontrack = (event) => {
        const track = event.track;
        if (track.kind === "video") {
          remoteStream.addTrack(track);
          setVideoTrack(track);

          // Attach to video element if available
          if (videoElementRef.current) {
            videoElementRef.current.srcObject = remoteStream;
          }

          track.onended = () => {
            setVideoTrack(null);
          };
        }
      };

      // 4. Handle ICE candidates
      const iceCandidates: RTCIceCandidateInit[] = [];

      pc.onicecandidate = async (event) => {
        if (event.candidate) {
          iceCandidates.push(event.candidate.toJSON());
          try {
            await avatarApi.sendIce(session.session_id, event.candidate.toJSON());
          } catch (e) {
            console.warn("Failed to send ICE candidate:", e);
          }
        }
      };

      pc.oniceconnectionstatechange = () => {
        const iceState = pc.iceConnectionState;
        if (iceState === "connected" || iceState === "completed") {
          setState("connected");
        } else if (iceState === "failed") {
          setState("failed");
          setError("ICE connection failed");
        } else if (iceState === "disconnected") {
          setState("disconnected");
        }
      };

      pc.onconnectionstatechange = () => {
        const connState = pc.connectionState;
        if (connState === "failed") {
          setState("failed");
          setError("Connection failed");
        } else if (connState === "disconnected") {
          setState("disconnected");
        }
      };

      // 5. Create and send SDP offer
      const offer = await pc.createOffer();
      await pc.setLocalDescription(offer);

      // Wait for ICE gathering to complete (or timeout)
      await new Promise<void>((resolve) => {
        if (pc.iceGatheringState === "complete") {
          resolve();
          return;
        }
        const timeout = setTimeout(resolve, 2000);
        pc.onicegatheringstatechange = () => {
          if (pc.iceGatheringState === "complete") {
            clearTimeout(timeout);
            resolve();
          }
        };
      });

      // Send offer with final SDP (includes gathered candidates)
      const answer = await avatarApi.sendOffer(session.session_id, {
        sdp: pc.localDescription!.sdp,
        type: "offer",
      });

      // 6. Set remote description
      await pc.setRemoteDescription(
        new RTCSessionDescription({ sdp: answer.sdp, type: "answer" })
      );
    } catch (e: any) {
      console.error("WebRTC init failed:", e);
      setError(e.message || "WebRTC connection failed");
      setState("failed");
      cleanup();
    }
  }, [avatarId, enabled, cleanup]);

  // Send PCM audio to avatar for animation
  const sendAudio = useCallback(
    async (pcmData: ArrayBuffer) => {
      if (!sessionIdRef.current) return;

      try {
        await fetch(
          `/avatar/api/v1/webrtc/sessions/${sessionIdRef.current}/animate`,
          {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              audio_base64: btoa(
                String.fromCharCode(...new Uint8Array(pcmData))
              ),
              fps: 15,
              resolution: "256x256",
            }),
          }
        );
      } catch (e) {
        console.warn("Failed to send audio for animation:", e);
      }
    },
    []
  );

  // Bind video element
  const bindVideoElement = useCallback(
    (el: HTMLVideoElement | null) => {
      videoElementRef.current = el;
      if (el && streamRef.current) {
        el.srcObject = streamRef.current;
      }
    },
    []
  );

  // Cleanup on unmount
  useEffect(() => {
    return () => cleanup();
  }, [cleanup]);

  // Auto-connect when enabled
  useEffect(() => {
    if (enabled && state === "idle" && avatarId) {
      init();
    }
    if (!enabled && state !== "idle") {
      cleanup();
    }
  }, [enabled, state, init, cleanup, avatarId]);

  return {
    state,
    videoTrack,
    error,
    sessionId: sessionIdRef.current,
    init,
    cleanup,
    sendAudio,
    bindVideoElement,
  };
}
