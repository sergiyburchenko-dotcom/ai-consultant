"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useChatStore } from "@/lib/store/chat";
import { useSettingsStore } from "@/lib/store/settings";
import { useStreamingMic, type SpeechSegment } from "./useStreamingMic";
import { ttsApi } from "@/lib/api/tts";
import { useAudioPlayback } from "./useAudioPlayback";
import type { ChatChunk } from "@/lib/types/chat";

interface UseRealTimeChatOptions {
  onTranscript?: (text: string) => void;
  onBotMessage?: (text: string) => void;
}

export function useRealTimeChat(options: UseRealTimeChatOptions = {}) {
  const { onTranscript, onBotMessage } = options;

  const ttsEnabled = useSettingsStore((s) => s.ttsEnabled);
  const ttsVoice = useSettingsStore((s) => s.ttsVoice);
  const ttsSpeed = useSettingsStore((s) => s.ttsSpeed);
  const streamEnabled = useSettingsStore((s) => s.streamResponses);

  const [isResponding, setIsResponding] = useState(false);
  const [botPartialText, setBotPartialText] = useState("");
  const [error, setError] = useState<string | null>(null);

  const wsRef = useRef<WebSocket | null>(null);
  const fullResponseRef = useRef("");
  const messageQueueRef = useRef<Array<{ text: string; resolve: () => void }>>([]);
  const isProcessingQueueRef = useRef(false);
  const currentAssistantIdRef = useRef<string | null>(null);

  // TTS queue for sentence-by-sentence synthesis
  const ttsQueueRef = useRef<string[]>([]);
  const isTtsPlayingRef = useRef(false);
  const pendingSentencesRef = useRef("");

  const {
    state: micState,
    audioLevel,
    partialText: micPartialText,
    duration,
    start: startMic,
    stop: stopMic,
  } = useStreamingMic({
    onSpeechSegment: (segment: SpeechSegment) => {
      if (segment.isFinal && segment.text.trim()) {
        onTranscript?.(segment.text);
        sendMessage(segment.text);
      }
    },
  });

  const { play: playAudio, stop: stopAudio } = useAudioPlayback({
    onStart: () => {},
    onEnd: () => {
      isTtsPlayingRef.current = false;
      processTtsQueue();
    },
    onError: () => {
      isTtsPlayingRef.current = false;
    },
  });

  const getWsBase = useCallback(() => {
    if (typeof window === "undefined") return "";
    return process.env.NEXT_PUBLIC_WS_URL || `ws://${window.location.host}`;
  }, []);

  const connectChatWs = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return;
    if (wsRef.current) wsRef.current.close();

    const base = getWsBase();
    if (!base) return;

    const ws = new WebSocket(`${base}/api/v1/chat/chat/ws`);

    ws.onopen = () => {
      console.log("[RTChat] Chat WS connected");
    };

    ws.onclose = () => {
      console.log("[RTChat] Chat WS disconnected, reconnecting in 3s...");
      setTimeout(() => connectChatWs(), 3000);
    };

    ws.onerror = (e) => {
      console.error("[RTChat] Chat WS error", e);
    };

    ws.onmessage = (event) => {
      try {
        const data: ChatChunk = JSON.parse(event.data);
        handleChunk(data);
      } catch (e) {
        console.error("[RTChat] Failed to parse WS message", e);
      }
    };

    wsRef.current = ws;
  }, [getWsBase]);

  const handleChunk = useCallback((chunk: ChatChunk) => {
    const { currentSessionId, streamingMessageId, appendToMessage, updateMessage, setStreaming } =
      useChatStore.getState();

    switch (chunk.type) {
      case "start": {
        const msgId = streamingMessageId || currentAssistantIdRef.current;
        if (msgId && currentSessionId) {
          updateMessage(currentSessionId, msgId, {
            metadata: { agent_type: chunk.agent_type },
          });
        }
        break;
      }
      case "content": {
        const text = chunk.delta || (chunk as any).content || "";
        if (text) {
          fullResponseRef.current += text;
          setBotPartialText(fullResponseRef.current);

          const msgId = streamingMessageId || currentAssistantIdRef.current;
          if (msgId && currentSessionId) {
            appendToMessage(currentSessionId, msgId, text);
          }

          // Sentence-level TTS: detect sentence boundaries
          if (ttsEnabled) {
            pendingSentencesRef.current += text;
            const sentences = pendingSentencesRef.current.match(/[^.!?]+[.!?]+/g);
            if (sentences) {
              for (const sentence of sentences) {
                ttsQueueRef.current.push(sentence.trim());
              }
              // Keep unfinished sentence in buffer
              const lastSentenceEnd = pendingSentencesRef.current.lastIndexOf(
                sentences[sentences.length - 1],
              );
              pendingSentencesRef.current = pendingSentencesRef.current
                .slice(lastSentenceEnd + sentences[sentences.length - 1].length)
                .trimStart();

              processTtsQueue();
            }
          }
        }
        break;
      }
      case "audio": {
        // Backend audio (currently null, frontend handles TTS)
        break;
      }
      case "end": {
        setIsResponding(false);
        setStreaming(false);
        setBotPartialText("");
        fullResponseRef.current = "";
        currentAssistantIdRef.current = null;

        // Flush remaining TTS buffer
        if (ttsEnabled && pendingSentencesRef.current.trim()) {
          ttsQueueRef.current.push(pendingSentencesRef.current.trim());
          pendingSentencesRef.current = "";
          processTtsQueue();
        }
        break;
      }
      case "error": {
        setError(chunk.error || "Unknown error");
        setIsResponding(false);
        setStreaming(false);
        break;
      }
    }
  }, [ttsEnabled]);

  const processTtsQueue = useCallback(async () => {
    if (isTtsPlayingRef.current || ttsQueueRef.current.length === 0) return;

    const sentence = ttsQueueRef.current.shift()!;
    isTtsPlayingRef.current = true;

    try {
      const blob = await ttsApi.synthesize({
        text: sentence,
        speaker: ttsVoice,
        speed: ttsSpeed,
        format: "wav",
      });
      await playAudio(blob);
    } catch (e) {
      console.error("[RTChat] TTS failed for sentence", e);
      isTtsPlayingRef.current = false;
      processTtsQueue();
    }
  }, [ttsVoice, ttsSpeed, playAudio]);

  const sendMessage = useCallback(
    (text: string) => {
      if (!text.trim() || isResponding) return;

      const sessionId = useChatStore.getState().currentSessionId;
      if (!sessionId) return;

      const { addMessage, setStreaming } = useChatStore.getState();
      addMessage(sessionId, { role: "user", content: text });

      const assistantId = addMessage(sessionId, {
        role: "assistant",
        content: "",
      });
      currentAssistantIdRef.current = assistantId;

      setStreaming(true, assistantId);
      setIsResponding(true);
      fullResponseRef.current = "";
      pendingSentencesRef.current = "";
      ttsQueueRef.current = [];

      if (wsRef.current?.readyState === WebSocket.OPEN && streamEnabled) {
        wsRef.current.send(
          JSON.stringify({
            type: "message",
            content: text,
            session_id: sessionId,
            tts: false, // Frontend handles TTS for streaming
            generate_avatar: false,
          }),
        );
      } else {
        // Fallback: non-streaming
        import("@/lib/api/backend").then(({ backendApi }) => {
          backendApi
            .sendMessage({
              message: text,
              session_id: sessionId,
              tts: false,
              stream: false,
            })
            .then((response) => {
              const { updateMessage, setStreaming } = useChatStore.getState();
              updateMessage(sessionId, assistantId, {
                content: response.content,
                metadata: response.metadata,
              });
              if (ttsEnabled) {
                pendingSentencesRef.current = response.content;
                const sentences = pendingSentencesRef.current.match(/[^.!?]+[.!?]+/g);
                if (sentences) {
                  for (const s of sentences) ttsQueueRef.current.push(s.trim());
                  processTtsQueue();
                }
              }
            })
            .catch((e) => {
              setError((e as Error).message);
            })
            .finally(() => {
              setIsResponding(false);
              useChatStore.getState().setStreaming(false);
            });
        });
      }
    },
    [isResponding, streamEnabled, ttsEnabled, processTtsQueue],
  );

  const stopResponse = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: "stop" }));
    }
    setIsResponding(false);
    setBotPartialText("");
    fullResponseRef.current = "";
    ttsQueueRef.current = [];
    pendingSentencesRef.current = "";
    stopAudio();
    useChatStore.getState().setStreaming(false);
  }, [stopAudio]);

  // Connect chat WS on mount
  useEffect(() => {
    connectChatWs();
    return () => {
      if (wsRef.current) {
        wsRef.current.close();
        wsRef.current = null;
      }
    };
  }, [connectChatWs]);

  // Ensure session exists
  useEffect(() => {
    const { currentSessionId, createSession } = useChatStore.getState();
    if (!currentSessionId) createSession();
  }, []);

  return {
    // Mic
    micState,
    audioLevel,
    micPartialText,
    duration,
    startMic,
    stopMic,
    // Chat
    isResponding,
    botPartialText,
    error,
    sendMessage,
    stopResponse,
    // TTS
    isSpeaking: isTtsPlayingRef.current,
  };
}
