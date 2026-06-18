"use client";

import { useEffect, useRef, useState } from "react";
import { useChatStore } from "@/lib/store/chat";
import { useSettingsStore } from "@/lib/store/settings";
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

  useEffect(() => {
    const msgId = useChatStore.getState().streamingMessageId;
    if (isStreaming && msgId) {
      lastStreamingMsgIdRef.current = msgId;
      setIsSpeaking(false);
      setAudioBlob(undefined);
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
            setIsSpeaking(true);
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
