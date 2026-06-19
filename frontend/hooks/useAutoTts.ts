"use client";

import { useEffect, useRef, useState } from "react";
import { useChatStore } from "@/lib/store/chat";
import { useSettingsStore } from "@/lib/store/settings";
import { ttsApi } from "@/lib/api/tts";

const TTS_DEBOUNCE_MS = 800;

export function useAutoTts() {
  const ttsEnabled = useSettingsStore((s) => s.ttsEnabled);
  const ttsVoice = useSettingsStore((s) => s.ttsVoice);
  const ttsSpeed = useSettingsStore((s) => s.ttsSpeed);
  const isStreaming = useChatStore((s) => s.isStreaming);
  const messages = useChatStore((s) => s.getCurrentSession()?.messages ?? []);

  const [audioBlob, setAudioBlob] = useState<Blob | undefined>(undefined);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [isSynthesizing, setIsSynthesizing] = useState(false);

  const wasStreamingRef = useRef(false);
  const lastStreamingMsgIdRef = useRef<string | null>(null);
  const ttsTriggeredRef = useRef(false);
  const debounceTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const triggerTts = (msgContent: string) => {
    if (!ttsEnabled || !msgContent || ttsTriggeredRef.current) return;
    ttsTriggeredRef.current = true;

    // Cancel any pending debounce
    if (debounceTimerRef.current) {
      clearTimeout(debounceTimerRef.current);
      debounceTimerRef.current = null;
    }

    setIsSynthesizing(true);
    ttsApi
      .synthesize({
        text: msgContent,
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
  };

  // When streaming starts, prepare for TTS
  useEffect(() => {
    const msgId = useChatStore.getState().streamingMessageId;
    if (isStreaming && msgId) {
      lastStreamingMsgIdRef.current = msgId;
      ttsTriggeredRef.current = false;
      setIsSpeaking(false);
      setAudioBlob(undefined);
    }
  }, [isStreaming]);

  // Watch for content chunks — trigger TTS on first chunk after debounce
  useEffect(() => {
    if (!isStreaming || !lastStreamingMsgIdRef.current || ttsTriggeredRef.current) return;

    const state = useChatStore.getState();
    const session = state.getCurrentSession();
    if (!session) return;

    const msg = session.messages.find((m) => m.id === lastStreamingMsgIdRef.current);
    if (!msg || !msg.content || msg.content.length < 10) return;

    // First meaningful content chunk arrived — debounce TTS
    if (!debounceTimerRef.current) {
      debounceTimerRef.current = setTimeout(() => {
        debounceTimerRef.current = null;
        if (!ttsTriggeredRef.current) {
          const currentState = useChatStore.getState();
          const currentSession = currentState.getCurrentSession();
          const currentMsg = currentSession?.messages.find(
            (m) => m.id === lastStreamingMsgIdRef.current
          );
          if (currentMsg?.content) {
            triggerTts(currentMsg.content);
          }
        }
      }, TTS_DEBOUNCE_MS);
    }
  }, [messages, isStreaming]);

  // When streaming ends, trigger TTS if not yet triggered
  useEffect(() => {
    if (wasStreamingRef.current && !isStreaming) {
      // Cancel debounce — trigger immediately with full text
      if (debounceTimerRef.current) {
        clearTimeout(debounceTimerRef.current);
        debounceTimerRef.current = null;
      }

      if (!ttsTriggeredRef.current) {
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

        triggerTts(msg.content);
      }

      lastStreamingMsgIdRef.current = null;
    }
    wasStreamingRef.current = isStreaming;
  }, [isStreaming, ttsEnabled, ttsVoice, ttsSpeed]);

  const stop = () => {
    setIsSpeaking(false);
    setAudioBlob(undefined);
    if (debounceTimerRef.current) {
      clearTimeout(debounceTimerRef.current);
      debounceTimerRef.current = null;
    }
  };

  return {
    audioBlob,
    isSpeaking,
    isSynthesizing,
    stop,
  };
}
