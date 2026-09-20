// Chat type definitions

export type MessageRole = "user" | "assistant" | "system";

export interface ChatMessage {
  id: string;
  role: MessageRole;
  content: string;
  timestamp: number;
  metadata?: {
    agent?: string;
    confidence?: number;
    reasoning?: string;
    audio_url?: string;
    avatar_video_url?: string;
    tool_calls?: ToolCall[];
    tokens?: number;
  };
}

export interface ToolCall {
  id: string;
  name: string;
  arguments: Record<string, unknown>;
  result?: unknown;
}

export interface ChatSession {
  id: string;
  user_id?: string;
  title?: string;
  started_at: number;
  last_activity: number;
  messages: ChatMessage[];
  metadata?: Record<string, unknown>;
}

export interface ChatRequest {
  message: string;
  session_id?: string;
  stream?: boolean;
  avatar?: boolean;
  tts?: boolean;
  language?: string;
}

export interface ChatChunk {
  type: "content" | "metadata" | "done" | "end" | "error" | "audio" | "avatar" | "video" | "start" | "session" | "sources";
  delta?: string;
  content?: string;
  metadata?: Record<string, unknown>;
  agent?: string;
  audio_url?: string;
  avatar_video_url?: string;
  video_url?: string;
  sources?: Array<{ title: string; url: string }>;
  error?: string;
  done?: boolean;
}

export interface ConversationHistory {
  session_id: string;
  messages: ChatMessage[];
  total: number;
}
