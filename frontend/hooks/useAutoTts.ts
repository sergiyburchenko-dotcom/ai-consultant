"use client";

import { useEffect, useRef, useState } from "react";
import { useChatStore } from "@/lib/store/chat";
import { useSettingsStore } from "@/lib/store/settings";
import { useAudioPlayback } from "./useAudioPlayback";
import { ttsApi } from "@/lib/api/tts";

export function useAutoTts() {
  const ttsEnabled = useSettingsStore((s) => s.ttsEnabled);
  const ttsVoice = useSettingsStore((s) => s.ttsVoice);
  const ttsSpeed = useSettingsStore((s) => s.ttsSpeed);
  const isStreaming = useChatStore((s) => s.isStreaming);

  const [audioBlob, setAudioBlob] = useState<Blob | undefined>(undefined);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [isSynthesizing, setIsSynthesizing] = useState(false);

  const wasStreamingRef = useRef(false);
  const lastStreamingMsgIdRef = useRef<string | null>(null);

  const { play, stop: stopPlayback } = useAudioPlayback({
    onStart: () => {
      console.log("[AutoTts] playback started");
      setIsSpeaking(true);
    },
    onEnd: () => {
      console.log("[AutoTts] playback ended");
      setIsSpeaking(false);
    },
    onError: (e) => {
      console.error("[AutoTts] playback error:", e);
      setIsSpeaking(false);
    },
  });

  const playRef = useRef(play);
  playRef.current = play;

  // Track streamingMessageId before it gets cleared
  useEffect(() => {
    const msgId = useChatStore.getState().streamingMessageId;
    console.log("[AutoTts] track effect: isStreaming=", isStreaming, "msgId=", msgId);
    if (isStreaming && msgId) {
      lastStreamingMsgIdRef.current = msgId;
    }
  }, [isStreaming]);

  // Detect when streaming ends
  useEffect(() => {
    console.log("[AutoTts] detect effect: wasStreaming=", wasStreamingRef.current, "isStreaming=", isStreaming, "lastMsgId=", lastStreamingMsgIdRef.current);
    if (wasStreamingRef.current && !isStreaming) {
      const msgId = lastStreamingMsgIdRef.current;
      if (!msgId) {
        console.log("[AutoTts] no lastMsgId, skip");
        wasStreamingRef.current = isStreaming;
        return;
      }

      const state = useChatStore.getState();
      const session = state.getCurrentSession();
      if (!session) {
        console.log("[AutoTts] no session, skip");
        wasStreamingRef.current = isStreaming;
        return;
      }

      const msg = session.messages.find((m) => m.id === msgId);
      if (!msg || !msg.content || msg.role !== "assistant") {
        console.log("[AutoTts] message not found or not assistant:", msg?.role, msg?.content?.substring(0, 50));
        wasStreamingRef.current = isStreaming;
        return;
      }

      console.log("[AutoTts] found message, ttsEnabled=", ttsEnabled, "text=", msg.content.substring(0, 50));
      if (ttsEnabled) {
        setIsSynthesizing(true);
        ttsApi
          .synthesize({
            text: msg.content,
            speaker: ttsVoice,
            speed: ttsSpeed,
            format: "wav",
          })
          .then((blob) => {
            console.log("[AutoTts] TTS synthesized, blob size=", blob.size, "type=", blob.type);
            setAudioBlob(blob);
            return playRef.current(blob);
          })
          .then(() => {
            console.log("[AutoTts] play() resolved");
          })
          .catch((e) => {
            console.error("[AutoTts] failed:", e);
          })
          .finally(() => {
            setIsSynthesizing(false);
          });
      }
      lastStreamingMsgIdRef.current = null;
    }
    wasStreamingRef.current = isStreaming;
  }, [isStreaming, ttsEnabled, ttsVoice, ttsSpeed]);

  const stop = () => {
    stopPlayback();
    setIsSpeaking(false);
    setAudioBlob(undefined);
  };

  return {
    audioBlob,
    isSpeaking,
    isSynthesizing,
    stop,
  };
}
