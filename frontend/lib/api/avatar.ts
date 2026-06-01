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
  listAvatars: () => avatarClient.get<AvatarListResponse>("/avatars/"),
  getAvatar: (id: string) => avatarClient.get<AvatarInfo>(`/avatars/${id}`),
  getDefault: () => avatarClient.get<AvatarInfo>("/avatars/default/info"),

  // Health
  health: () => avatarClient.get("/health/"),
  ready: () => avatarClient.get("/health/ready"),

  // WebRTC session
  createSession: (avatarId?: string): Promise<WebRTCSession> =>
    avatarClient.post<WebRTCSession>("/webrtc/sessions", undefined, {
      params: avatarId ? { avatar_id: avatarId } : undefined,
    }),

  sendOffer: (sessionId: string, offer: WebRTCOffer) =>
    avatarClient.post<WebRTCAnswer>(`/webrtc/sessions/${sessionId}/offer`, offer),

  sendIce: (sessionId: string, candidate: RTCIceCandidateInit) =>
    avatarClient.post(`/webrtc/sessions/${sessionId}/ice`, candidate),

  closeSession: (sessionId: string) =>
    avatarClient.delete(`/webrtc/sessions/${sessionId}`),

  // Direct animation (fallback if WebRTC not available)
  animateFromAudio: (audioBlob: Blob, avatarId: string, fps: number = 25) => {
    const formData = new FormData();
    formData.append("audio", audioBlob, "audio.wav");
    formData.append("avatar_id", avatarId);
    formData.append("fps", String(fps));
    return avatarClient.upload<{ frames_base64: string[]; frame_count: number }>(
      "/animate/from-audio",
      formData,
    );
  },
};
