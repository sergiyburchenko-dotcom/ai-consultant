// TTS client
import { ttsClient } from "./client";

export interface TTSOptions {
  text: string;
  speaker?: "uk_ua_001" | "uk_ua_002";
  speed?: number;
  format?: "wav" | "mp3" | "opus" | "pcm";
}

export const ttsApi = {
  // Synthesize → returns audio blob
  synthesize: async (opts: TTSOptions): Promise<Blob> => {
    return ttsClient.post<Blob>("/v1/tts", opts, {
      headers: { "Content-Type": "application/json", Accept: "audio/*" },
    });
  },

  // Get playable URL
  synthesizeUrl: (opts: TTSOptions): string => {
    const params = new URLSearchParams();
    params.set("text", opts.text);
    if (opts.speaker) params.set("speaker", opts.speaker);
    if (opts.speed) params.set("speed", String(opts.speed));
    if (opts.format) params.set("format", opts.format);
    const base = ttsClient.getBaseUrl();
    return `${base}/v1/tts?${params.toString()}`;
  },

  // List voices
  listVoices: () => ttsClient.get<{ voices: { id: string; name: string; gender: string; language: string }[] }>("/v1/speakers"),
};
