// STT client
import { sttClient } from "./client";

export interface STTResult {
  text: string;
  language: string;
  duration: number;
  segments?: Array<{
    start: number;
    end: number;
    text: string;
    confidence?: number;
  }>;
}

export const sttApi = {
  // Transcribe audio file
  transcribe: async (audioBlob: Blob, language: string = "uk"): Promise<STTResult> => {
    const formData = new FormData();
    formData.append("audio_file", audioBlob, "audio.wav");
    formData.append("language", language);
    return sttClient.upload<STTResult>("/v1/transcribe", formData);
  },

  // Get WebSocket URL for streaming
  streamUrl: (): string => {
    const base = sttClient.getBaseUrl();
    return base.replace(/^http/, "ws") + "/v1/ws";
  },
};
