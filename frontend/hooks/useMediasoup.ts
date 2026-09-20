"use client";

import { useCallback, useEffect, useRef, useState } from "react";

export type MediasoupState =
  | "idle"
  | "connecting"
  | "connected"
  | "failed"
  | "disconnected";

interface UseMediasoupOpts {
  roomId?: string;
  enabled?: boolean;
}

export function useMediasoup(opts: UseMediasoupOpts = {}) {
  const { roomId = "avatar-room", enabled = true } = opts;

  const [state, setState] = useState<MediasoupState>("idle");
  const [videoTrack, setVideoTrack] = useState<MediaStreamTrack | null>(null);
  const [error, setError] = useState<string | null>(null);

  const wsRef = useRef<WebSocket | null>(null);
  const deviceRef = useRef<any>(null);
  const recvTransportRef = useRef<any>(null);
  const consumerRef = useRef<any>(null);
  const videoElementRef = useRef<HTMLVideoElement | null>(null);

  const cleanup = useCallback(() => {
    if (consumerRef.current) {
      consumerRef.current.close();
      consumerRef.current = null;
    }
    if (recvTransportRef.current) {
      recvTransportRef.current.close();
      recvTransportRef.current = null;
    }
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
    deviceRef.current = null;
    setVideoTrack(null);
    setState("idle");
  }, []);

  const init = useCallback(async () => {
    if (!enabled) return;

    try {
      setState("connecting");
      setError(null);

      // Dynamic import mediasoup-client (only in browser)
      const { Device } = await import("mediasoup-client");

      const device = new Device();
      deviceRef.current = device;

      // Connect WebSocket
      const wsUrl =
        process.env.NEXT_PUBLIC_MEDIASOUP_URL
          ? `${process.env.NEXT_PUBLIC_MEDIASOUP_URL}`
          : "/mediasoup/ws";
      const ws = new WebSocket(wsUrl);
      wsRef.current = ws;

      await new Promise<void>((resolve, reject) => {
        ws.onopen = () => resolve();
        ws.onerror = () => reject(new Error("WebSocket connection failed"));
        ws.onclose = () => reject(new Error("WebSocket closed"));
      });

      // Join room
      const peerId = `peer-${Date.now()}`;
      ws.send(
        JSON.stringify({
          type: "join",
          roomId,
          peerId,
          rtpCapabilities: null, // Will be set after getting router capabilities
        })
      );

      // Wait for joined response
      const joinedMsg = await waitForMessage(ws, "joined");
      const routerRtpCapabilities = joinedMsg.routerRtpCapabilities;

      // Load device
      await device.load({ routerRtpCapabilities });
      console.log("[Mediasoup] Device loaded");

      // Create recv transport
      ws.send(JSON.stringify({ type: "createRecvTransport" }));
      const transportMsg = await waitForMessage(ws, "recvTransportCreated");

      const recvTransport = device.createRecvTransport({
        id: transportMsg.id,
        iceParameters: transportMsg.iceParameters,
        iceCandidates: transportMsg.iceCandidates,
        dtlsParameters: transportMsg.dtlsParameters,
      });

      recvTransportRef.current = recvTransport;

      // Handle transport connect
      recvTransport.on("connect", async ({ dtlsParameters }: any, callback: any, errback: any) => {
        try {
          ws.send(
            JSON.stringify({
              type: "connectTransport",
              transportId: transportMsg.id,
              dtlsParameters,
            })
          );
          await waitForMessage(ws, "transportConnected");
          callback();
        } catch (err) {
          errback(err);
        }
      });

      // Set up message handler BEFORE sending updateRtpCapabilities
      // so we don't miss newProducer notifications
      ws.onmessage = async (event) => {
        const msg = JSON.parse(event.data);
        console.log("[Mediasoup] WS message:", msg.type);

        if (msg.type === "newProducer") {
          console.log("[Mediasoup] New producer available:", msg.producerId);
          try {
            ws.send(
              JSON.stringify({
                type: "consume",
                producerId: msg.producerId,
              })
            );
          } catch (err) {
            console.error("[Mediasoup] Consume request failed:", err);
          }
        }

        if (msg.type === "consumed") {
          console.log("[Mediasoup] Consuming producer:", msg.producerId);
          try {
            const consumer = await recvTransport.consume({
              id: msg.id,
              producerId: msg.producerId,
              kind: msg.kind,
              rtpParameters: msg.rtpParameters,
            });

            consumerRef.current = consumer;

            // Resume consumer on server
            ws.send(
              JSON.stringify({
                type: "resume",
                consumerId: consumer.id,
              })
            );

            const track = consumer.track;
            setVideoTrack(track);
            console.log("[Mediasoup] Consumer track received:", track.kind);
          } catch (err) {
            console.error("[Mediasoup] consume failed:", err);
          }
        }
      };

      // Tell server our rtpCapabilities so it can auto-notify us of producers
      ws.send(
        JSON.stringify({
          type: "updateRtpCapabilities",
          rtpCapabilities: device.rtpCapabilities,
        })
      );

      setState("connected");
      console.log("[Mediasoup] Connected and consuming");
    } catch (err: any) {
      console.error("[Mediasoup] Init failed:", err);
      setError(err.message);
      setState("failed");
      cleanup();
    }
  }, [roomId, enabled, cleanup]);

  const bindVideoElement = useCallback(
    (element: HTMLVideoElement | null) => {
      videoElementRef.current = element;

      if (element && videoTrack) {
        const stream = new MediaStream([videoTrack]);
        element.srcObject = stream;
        element.play().catch(() => {});
      }
    },
    [videoTrack]
  );

  useEffect(() => {
    if (videoElementRef.current && videoTrack) {
      const stream = new MediaStream([videoTrack]);
      videoElementRef.current.srcObject = stream;
      videoElementRef.current.play().catch(() => {});
    }
  }, [videoTrack]);

  useEffect(() => {
    if (enabled) {
      init();
    }

    return () => {
      cleanup();
    };
  }, [enabled, init, cleanup]);

  return {
    state,
    videoTrack,
    error,
    bindVideoElement,
    cleanup,
  };
}

// Helper: wait for a specific message type
function waitForMessage(ws: WebSocket, type: string): Promise<any> {
  return new Promise((resolve, reject) => {
    const timeout = setTimeout(() => {
      ws.removeEventListener("message", handler);
      reject(new Error(`Timeout waiting for ${type}`));
    }, 10000);

    const handler = (event: MessageEvent) => {
      const msg = JSON.parse(event.data);
      if (msg.type === type) {
        clearTimeout(timeout);
        ws.removeEventListener("message", handler);
        resolve(msg);
      }
    };

    ws.addEventListener("message", handler);
  });
}
