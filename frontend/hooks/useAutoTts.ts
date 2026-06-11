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
    onStart: () => setIsSpeaking(true),
    onEnd: () => setIsSpeaking(false),
    onError: () => setIsSpeaking(false),
  });

  const playRef = useRef(play);
  playRef.current = play;

  useEffect(() => {
    const msgId = useChatStore.getState().streamingMessageId;
    if (isStreaming && msgId) {
      lastStreamingMsgIdRef.current = msgId;
    }
  }, [isStreaming]);

  useEffect(() => {
    if (wasStreamingRef.current && !isStreaming) {
      const msgId = lastStreamingMsgIdRef.current;
      if (!msgId) {
        wasStreamingRef.current = isStreaming;
        return;
      }

      const state = useChatStore.getState();
      const session = state.getCurrentSession();
      if (!session) {
        wasStreamingRef.current = isStreaming;
        return;
      }

      const msg = session.messages.find((m) => m.id === msgId);
      if (!msg || !msg.content || msg.role !== "assistant") {
        wasStreamingRef.current = isStreaming;
        return;
      }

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
            setAudioBlob(blob);
            return playRef.current(blob);
          })
          .catch(() => {})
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
