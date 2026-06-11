// TTS client
import { ttsClient } from "./client";
import { base64ToBlob } from "@/lib/utils/audio";

export interface TTSOptions {
  text: string;
  speaker?: "uk_ua_001" | "uk_ua_002";
  speed?: number;
  format?: "wav" | "mp3" | "opus" | "pcm";
}

export interface TTSResponse {
  audio_base64?: string;
  audio_url?: string;
  duration?: number;
  sample_rate?: number;
  speaker?: string;
  format?: string;
}

export const ttsApi = {
  // Synthesize → returns audio blob
  synthesize: async (opts: TTSOptions): Promise<Blob> => {
    const result = await ttsClient.post<TTSResponse>("/v1/tts", opts, {
      headers: { "Content-Type": "application/json", Accept: "application/json" },
    });

    if (result.audio_base64) {
      const format = opts.format || "wav";
      const mimeMap: Record<string, string> = {
        wav: "audio/wav",
        mp3: "audio/mpeg",
        opus: "audio/opus",
        pcm: "audio/pcm",
      };
      return base64ToBlob(result.audio_base64, mimeMap[format] || "audio/wav");
    }

    if (result.audio_url) {
      const resp = await fetch(result.audio_url);
      return resp.blob();
    }

    throw new Error("No audio in TTS response");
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
