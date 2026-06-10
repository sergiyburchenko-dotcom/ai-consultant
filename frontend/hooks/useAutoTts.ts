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
  const streamingMessageId = useChatStore((s) => s.streamingMessageId);

  const [audioBlob, setAudioBlob] = useState<Blob | undefined>(undefined);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [isSynthesizing, setIsSynthesizing] = useState(false);

  const wasStreamingRef = useRef(false);
  const lastMessageIdRef = useRef<string | null>(null);

  const { play, stop: stopPlayback, isPlaying } = useAudioPlayback({
    onStart: () => setIsSpeaking(true),
    onEnd: () => setIsSpeaking(false),
    onError: () => setIsSpeaking(false),
  });

  // Detect when streaming ends
  useEffect(() => {
    if (wasStreamingRef.current && !isStreaming && streamingMessageId) {
      const state = useChatStore.getState();
      const session = state.getCurrentSession();
      if (!session) return;

      const msg = session.messages.find((m) => m.id === streamingMessageId);
      if (msg && msg.content && msg.role === "assistant") {
        lastMessageIdRef.current = streamingMessageId;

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
              return play(blob);
            })
            .catch((e) => {
              console.error("Auto-TTS failed", e);
            })
            .finally(() => {
              setIsSynthesizing(false);
            });
        }
      }
    }
    wasStreamingRef.current = isStreaming;
  }, [isStreaming, streamingMessageId, ttsEnabled, ttsVoice, ttsSpeed, play]);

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
    isPlaying,
  };
}
