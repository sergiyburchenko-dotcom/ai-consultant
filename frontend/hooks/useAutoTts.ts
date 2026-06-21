"use client";

import { useEffect, useRef, useState } from "react";
import { useChatStore } from "@/lib/store/chat";
import { useSettingsStore } from "@/lib/store/settings";
import { ttsApi } from "@/lib/api/tts";

const SENTENCE_REGEX = /[.!?]\s|\n/g;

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
  const spokenUpToRef = useRef(0);
  const sentenceQueueRef = useRef<string[]>([]);
  const playingRef = useRef(false);
  const audioContextRef = useRef<AudioContext | null>(null);
  const nextPlayTimeRef = useRef(0);

  const getAudioContext = () => {
    if (!audioContextRef.current) {
      audioContextRef.current = new AudioContext();
    }
    return audioContextRef.current;
  };

  const playSentenceAudio = async (blob: Blob) => {
    const ctx = getAudioContext();
    const arrayBuffer = await blob.arrayBuffer();
    const audioBuffer = await ctx.decodeAudioData(arrayBuffer);

    const source = ctx.createBufferSource();
    source.buffer = audioBuffer;
    source.connect(ctx.destination);

    const startTime = Math.max(ctx.currentTime, nextPlayTimeRef.current);
    source.start(startTime);
    nextPlayTimeRef.current = startTime + audioBuffer.duration;

    return new Promise<void>((resolve) => {
      source.onended = () => resolve();
    });
  };

  const synthesizeSentence = async (text: string) => {
    if (!ttsEnabled || !text.trim()) return;
    try {
      setIsSynthesizing(true);
      const blob = await ttsApi.synthesize({
        text: text.trim(),
        speaker: ttsVoice,
        speed: ttsSpeed,
        format: "wav",
      });
      return blob;
    } catch {
      return undefined;
    } finally {
      setIsSynthesizing(false);
    }
  };

  const processQueue = async () => {
    if (playingRef.current) return;
    playingRef.current = true;
    setIsSpeaking(true);

    while (sentenceQueueRef.current.length > 0) {
      const sentence = sentenceQueueRef.current.shift()!;
      const blob = await synthesizeSentence(sentence);
      if (blob) {
        setAudioBlob(blob);
        await playSentenceAudio(blob);
      }
    }

    playingRef.current = false;
    setIsSpeaking(false);
  };

  const extractSentences = (text: string, upTo: number) => {
    const slice = text.slice(upTo);
    const sentences: string[] = [];
    let lastIndex = 0;
    let match;

    SENTENCE_REGEX.lastIndex = 0;
    while ((match = SENTENCE_REGEX.exec(slice)) !== null) {
      const end = match.index + match[0].length;
      sentences.push(slice.slice(lastIndex, end));
      lastIndex = end;
    }

    return {
      sentences,
      consumedChars: lastIndex,
    };
  };

  // When streaming starts, reset
  useEffect(() => {
    if (isStreaming) {
      const msgId = useChatStore.getState().streamingMessageId;
      if (msgId) {
        lastStreamingMsgIdRef.current = msgId;
        spokenUpToRef.current = 0;
        sentenceQueueRef.current = [];
        playingRef.current = false;
        nextPlayTimeRef.current = 0;
        setIsSpeaking(false);
        setAudioBlob(undefined);

        // Stop any currently playing audio
        if (audioContextRef.current) {
          audioContextRef.current.close();
          audioContextRef.current = null;
        }
      }
    }
  }, [isStreaming]);

  // Watch for content chunks — extract sentences and queue for TTS
  useEffect(() => {
    if (!isStreaming || !lastStreamingMsgIdRef.current || !ttsEnabled) return;

    const state = useChatStore.getState();
    const session = state.getCurrentSession();
    if (!session) return;

    const msg = session.messages.find((m) => m.id === lastStreamingMsgIdRef.current);
    if (!msg || !msg.content) return;

    const { sentences, consumedChars } = extractSentences(
      msg.content,
      spokenUpToRef.current
    );

    if (sentences.length > 0) {
      spokenUpToRef.current += consumedChars;
      sentenceQueueRef.current.push(...sentences);
      processQueue();
    }
  }, [messages, isStreaming, ttsEnabled, ttsVoice, ttsSpeed]);

  // When streaming ends, flush remaining text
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

      // Flush remaining text as one sentence
      const remaining = msg.content.slice(spokenUpToRef.current).trim();
      if (remaining && ttsEnabled) {
        sentenceQueueRef.current.push(remaining);
        processQueue();
      }

      lastStreamingMsgIdRef.current = null;
    }
    wasStreamingRef.current = isStreaming;
  }, [isStreaming, ttsEnabled, ttsVoice, ttsSpeed]);

  const stop = () => {
    setIsSpeaking(false);
    setAudioBlob(undefined);
    sentenceQueueRef.current = [];
    playingRef.current = false;
    nextPlayTimeRef.current = 0;
    if (audioContextRef.current) {
      audioContextRef.current.close();
      audioContextRef.current = null;
    }
  };

  return {
    audioBlob,
    isSpeaking,
    isSynthesizing,
    stop,
  };
}
