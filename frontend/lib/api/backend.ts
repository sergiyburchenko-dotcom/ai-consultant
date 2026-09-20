// Backend API client
import { backendClient } from "./client";
import type { HealthResponse } from "@/lib/types/api";
import type { ChatMessage, ChatRequest, ConversationHistory } from "@/lib/types/chat";

export const backendApi = {
  // Health
  health: () => backendClient.get<HealthResponse>("/health"),
  ready: () => backendClient.get<HealthResponse>("/ready"),

  // Chat (REST)
  sendMessage: (req: ChatRequest) => backendClient.post<ChatMessage>("/api/v1/chat/chat/", req),

  getHistory: (sessionId: string) =>
    backendClient.get<ConversationHistory>(`/api/v1/chat/history/${sessionId}`),

  deleteSession: (sessionId: string) =>
    backendClient.delete(`/api/v1/chat/sessions/${sessionId}`),

  listSessions: () => backendClient.get<{ sessions: ConversationHistory[] }>("/api/v1/chat/sessions"),

  // University info
  getUniversityInfo: () => backendClient.get("/api/v1/university/info"),
  getFaculties: () => backendClient.get("/api/v1/university/faculties"),
  getSpecialties: (facultyId?: string) =>
    backendClient.get("/api/v1/university/specialties", facultyId ? { faculty_id: facultyId } : undefined),

  // Tickets
  createTicket: (data: {
    question: string;
    user_email?: string;
    priority?: string;
  }) => backendClient.post("/api/v1/tickets/", data),

  // Analytics
  trackEvent: (eventType: string, data: Record<string, unknown>) =>
    backendClient.post("/api/v1/analytics/events", { type: eventType, data }),
};
