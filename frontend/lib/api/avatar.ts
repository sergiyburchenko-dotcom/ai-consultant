// Avatar client
import { avatarClient } from "./client";
import type {
  AvatarInfo,
  AvatarListResponse,
  WebRTCSession,
  WebRTCOffer,
  WebRTCAnswer,
} from "@/lib/types/avatar";

export const avatarApi = {
  // List avatars
  listAvatars: () => avatarClient.get<AvatarListResponse>("/api/v1/avatars/"),
  getAvatar: (id: string) => avatarClient.get<AvatarInfo>(`/api/v1/avatars/${id}`),
  getDefault: () => avatarClient.get<AvatarInfo>("/api/v1/avatars/default/info"),

  // Health
  health: () => avatarClient.get("/api/v1/health/"),
  ready: () => avatarClient.get("/api/v1/health/ready"),

  // WebRTC session
  createSession: (avatarId?: string): Promise<WebRTCSession> =>
    avatarClient.post<WebRTCSession>("/api/v1/webrtc/sessions", undefined, {
      params: avatarId ? { avatar_id: avatarId } : undefined,
    }),

  sendOffer: (sessionId: string, offer: WebRTCOffer) =>
    avatarClient.post<WebRTCAnswer>(`/api/v1/webrtc/sessions/${sessionId}/offer`, offer),

  sendIce: (sessionId: string, candidate: RTCIceCandidateInit) =>
    avatarClient.post(`/api/v1/webrtc/sessions/${sessionId}/ice`, candidate),

  closeSession: (sessionId: string) =>
    avatarClient.delete(`/api/v1/webrtc/sessions/${sessionId}`),

  // Direct animation (fallback if WebRTC not available)
  animateFromAudio: (audioBlob: Blob, avatarId: string, fps: number = 25) => {
    const formData = new FormData();
    formData.append("audio", audioBlob, "audio.wav");
    formData.append("avatar_id", avatarId);
    formData.append("fps", String(fps));
    return avatarClient.upload<{ frames_base64: string[]; frame_count: number }>(
      "/api/v1/animate/from-audio",
      formData,
    );
  },
};
