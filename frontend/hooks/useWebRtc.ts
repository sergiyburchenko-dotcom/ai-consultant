"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { avatarApi } from "@/lib/api/avatar";

export type RTCConnectionState =
  | "new"
  | "connecting"
  | "connected"
  | "disconnected"
  | "failed"
  | "closed";

interface UseWebRTCOptions {
  avatarId: string;
  enabled?: boolean;
  onFrame?: (frame: ArrayBuffer | string) => void;
  onError?: (error: Error) => void;
}

const DEFAULT_ICE_SERVERS: RTCIceServer[] = [
  { urls: "stun:stun.l.google.com:19302" },
  { urls: "stun:stun1.l.google.com:19302" },
];

export function useWebRTC(options: UseWebRTCOptions) {
  const { avatarId, enabled = true, onFrame, onError } = options;

  const [state, setState] = useState<RTCConnectionState>("new");
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const pcRef = useRef<RTCPeerConnection | null>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  const createSession = useCallback(async () => {
    try {
      const session = await avatarApi.createSession(avatarId);
      return session;
    } catch (e) {
      throw e;
    }
  }, [avatarId]);

  const connect = useCallback(async () => {
    if (!enabled) return;
    if (pcRef.current) return;

    try {
      setState("connecting");
      setError(null);

      // 1. Create A2A session
      const session = await createSession();
      setSessionId(session.session_id);

      // 2. Create peer connection
      const iceServers = session.ice_servers?.length ? session.ice_servers : DEFAULT_ICE_SERVERS;
      const pc = new RTCPeerConnection({ iceServers });
      pcRef.current = pc;

      pc.onconnectionstatechange = () => {
        setState(pc.connectionState as RTCConnectionState);
        if (pc.connectionState === "failed") {
          setError("Connection failed");
          onError?.(new Error("WebRTC connection failed"));
        }
      };

      pc.onicecandidate = (event) => {
        if (event.candidate && sessionId) {
          avatarApi
            .sendIce(sessionId, event.candidate.toJSON())
            .catch((e) => console.error("ICE send failed", e));
        }
      };

      pc.ontrack = (event) => {
        if (event.track.kind === "video" && videoRef.current) {
          videoRef.current.srcObject = event.streams[0];
        }
      };

      // 3. Create offer
      const offer = await pc.createOffer({ offerToReceiveVideo: true, offerToReceiveAudio: true });
      await pc.setLocalDescription(offer);

      // 4. Send offer via A2A
      const answer = await avatarApi.sendOffer(session.session_id, {
        sdp: offer.sdp || "",
        type: "offer",
      });

      // 5. Set remote description
      await pc.setRemoteDescription({ type: "answer", sdp: answer.sdp });

      setState("connected");
    } catch (e) {
      const err = e as Error;
      setError(err.message);
      setState("failed");
      onError?.(err);
    }
  }, [enabled, createSession, sessionId, onError]);

  const disconnect = useCallback(async () => {
    if (pcRef.current) {
      pcRef.current.close();
      pcRef.current = null;
    }
    if (sessionId) {
      try {
        await avatarApi.closeSession(sessionId);
      } catch (e) {
        console.error("Failed to close session", e);
      }
    }
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
    setSessionId(null);
    setState("closed");
  }, [sessionId]);

  // Auto-connect/disconnect based on enabled
  useEffect(() => {
    if (enabled) {
      void connect();
    } else {
      void disconnect();
    }
    return () => {
      void disconnect();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [enabled, avatarId]);

  return {
    state,
    sessionId,
    error,
    connect,
    disconnect,
    videoRef,
    canvasRef,
  };
}
