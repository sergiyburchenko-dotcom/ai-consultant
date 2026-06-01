// Avatar type definitions

export interface AvatarInfo {
  id: string;
  name: string;
  description?: string;
  image_url: string;
  thumbnail_url?: string;
  gender?: string;
  age_range?: string;
  style?: string;
  is_default: boolean;
  metadata?: Record<string, unknown>;
}

export interface AvatarListResponse {
  avatars: AvatarInfo[];
  total: number;
}

export interface WebRTCOffer {
  sdp: string;
  type: "offer";
}

export interface WebRTCAnswer {
  sdp: string;
  type: "answer";
  session_id: string;
}

export interface WebRTCIceCandidate {
  candidate: string;
  sdpMid?: string;
  sdpMLineIndex?: number;
}

export interface WebRTCSession {
  session_id: string;
  avatar_id: string;
  ice_servers: RTCIceServer[];
}

export interface AvatarStatus {
  state: "idle" | "loading" | "ready" | "speaking" | "error";
  message?: string;
  current_session_id?: string;
}
