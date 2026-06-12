"use client";

import { useCallback, useRef, useState, useEffect } from "react";

interface UseWebRtcOptions {
  iceServers?: RTCIceServer[];
  onRemoteStream?: (stream: MediaStream) => void;
  onConnectionStateChange?: (state: RTCPeerConnectionState) => void;
}

interface WebRtcSession {
  sessionId: string;
  peerConnection: RTCPeerConnection;
}

export function useWebRtc(options: UseWebRtcOptions = {}) {
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [connectionState, setConnectionState] = useState<RTCPeerConnectionState>("new");
  const [remoteStream, setRemoteStream] = useState<MediaStream | null>(null);
  const [error, setError] = useState<string | null>(null);

  const pcRef = useRef<RTCPeerConnection | null>(null);
  const sessionRef = useRef<string | null>(null);

  const getBaseUrl = () => {
    if (typeof window === "undefined") return "";
    return "/avatar";
  };

  const getIceServers = useCallback((): RTCIceServer[] => {
    return options.iceServers || [
      { urls: "stun:stun.l.google.com:19302" },
    ];
  }, [options.iceServers]);

  const connect = useCallback(async (avatarId?: string) => {
    try {
      setError(null);

      // 1. Create session on server
      const baseUrl = getBaseUrl();
      const params = avatarId ? `?avatar_id=${encodeURIComponent(avatarId)}` : "";
      const sessionResp = await fetch(`${baseUrl}/api/v1/webrtc/sessions${params}`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-Internal-Token": process.env.NEXT_PUBLIC_INTERNAL_TOKEN || "",
        },
      });

      if (!sessionResp.ok) {
        throw new Error(`Failed to create session: ${sessionResp.statusText}`);
      }

      const sessionData = await sessionResp.json();
      const sid = sessionData.session_id;
      const iceServers = sessionData.ice_servers || getIceServers();

      // 2. Create RTCPeerConnection
      const pc = new RTCPeerConnection({
        iceServers: iceServers.map((s: any) => ({
          urls: Array.isArray(s.urls) ? s.urls : [s.urls],
          ...(s.username ? { username: s.username } : {}),
          ...(s.credential ? { credential: s.credential } : {}),
        })),
      });

      pcRef.current = pc;
      sessionRef.current = sid;

      // 3. Handle remote stream
      pc.ontrack = (event) => {
        const stream = event.streams[0] || new MediaStream([event.track]);
        setRemoteStream(stream);
        options.onRemoteStream?.(stream);
      };

      // 4. Handle connection state
      pc.onconnectionstatechange = () => {
        const state = pc.connectionState;
        setConnectionState(state);
        options.onConnectionStateChange?.(state);

        if (state === "failed") {
          setError("WebRTC connection failed");
        }
      };

      pc.oniceconnectionstatechange = () => {
        // ICE connection state changes
      };

      // 5. Create offer with video receive enabled
      const offer = await pc.createOffer({ offerToReceiveVideo: true, offerToReceiveAudio: false });
      await pc.setLocalDescription(offer);

      // 6. Send offer to server
      const offerResp = await fetch(`${baseUrl}/api/v1/webrtc/sessions/${sid}/offer`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-Internal-Token": process.env.NEXT_PUBLIC_INTERNAL_TOKEN || "",
        },
        body: JSON.stringify({
          sdp: pc.localDescription!.sdp,
          type: pc.localDescription!.type,
          avatar_id: avatarId,
        }),
      });

      if (!offerResp.ok) {
        throw new Error(`Failed to send offer: ${offerResp.statusText}`);
      }

      const answerData = await offerResp.json();

      // 7. Set remote description (answer)
      await pc.setRemoteDescription(
        new RTCSessionDescription({
          sdp: answerData.sdp,
          type: answerData.type as RTCSdpType,
        })
      );

      // 8. Handle ICE candidates
      pc.onicecandidate = async (event) => {
        if (event.candidate) {
          try {
            const resp = await fetch(`${baseUrl}/api/v1/webrtc/sessions/${sid}/ice`, {
              method: "POST",
              headers: {
                "Content-Type": "application/json",
                "X-Internal-Token": process.env.NEXT_PUBLIC_INTERNAL_TOKEN || "",
              },
              body: JSON.stringify({
                candidate: event.candidate.candidate,
                sdpMid: event.candidate.sdpMid,
                sdpMLineIndex: event.candidate.sdpMLineIndex,
              }),
            });

            if (resp.ok) {
              const data = await resp.json();
              if (data.candidates && Array.isArray(data.candidates)) {
                for (const c of data.candidates) {
                  try {
                    await pc.addIceCandidate(
                      new RTCIceCandidate({
                        candidate: c.candidate,
                        sdpMid: c.sdpMid,
                        sdpMLineIndex: c.sdpMLineIndex,
                      })
                    );
                  } catch (e) {
                    // Best effort
                  }
                }
              }
            }
          } catch (e) {
            // ICE candidate sending is best-effort
          }
        }
      };

      setSessionId(sid);
      return sid;

    } catch (e) {
      const err = e as Error;
      console.error("[WebRTC] Connect failed:", err);
      setError(err.message);
      return null;
    }
  }, [getIceServers, options]);

  const disconnect = useCallback(async () => {
    const baseUrl = getBaseUrl();

    if (pcRef.current) {
      pcRef.current.close();
      pcRef.current = null;
    }

    if (sessionRef.current) {
      try {
        await fetch(`${baseUrl}/api/v1/webrtc/sessions/${sessionRef.current}`, {
          method: "DELETE",
          headers: {
            "X-Internal-Token": process.env.NEXT_PUBLIC_INTERNAL_TOKEN || "",
          },
        });
      } catch (e) {
        // Best effort cleanup
      }
      sessionRef.current = null;
    }

    setSessionId(null);
    setConnectionState("closed");
    setRemoteStream(null);
  }, []);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (pcRef.current) {
        pcRef.current.close();
      }
    };
  }, []);

  return {
    sessionId,
    connectionState,
    remoteStream,
    error,
    connect,
    disconnect,
    peerConnection: pcRef.current,
  };
}
