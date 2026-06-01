// Zustand chat store
import { create } from "zustand";
import { persist, createJSONStorage } from "zustand/middleware";
import type { ChatMessage, ChatSession } from "@/lib/types/chat";
import { generateId } from "@/lib/utils";

interface ChatState {
  sessions: Record<string, ChatSession>;
  currentSessionId: string | null;
  isStreaming: boolean;
  streamingMessageId: string | null;
  selectedAgent: string | null;

  // Actions
  createSession: (id?: string) => string;
  setCurrentSession: (id: string) => void;
  addMessage: (sessionId: string, message: Omit<ChatMessage, "id" | "timestamp">) => string;
  updateMessage: (sessionId: string, messageId: string, updates: Partial<ChatMessage>) => void;
  appendToMessage: (sessionId: string, messageId: string, delta: string) => void;
  deleteSession: (sessionId: string) => void;
  clearHistory: (sessionId: string) => void;
  setStreaming: (streaming: boolean, messageId?: string) => void;
  setSelectedAgent: (agent: string | null) => void;
  getCurrentSession: () => ChatSession | null;
  getCurrentMessages: () => ChatMessage[];
}

export const useChatStore = create<ChatState>()(
  persist(
    (set, get) => ({
      sessions: {},
      currentSessionId: null,
      isStreaming: false,
      streamingMessageId: null,
      selectedAgent: null,

      createSession: (id?: string) => {
        const sessionId = id || generateId("session");
        set((state) => ({
          sessions: {
            ...state.sessions,
            [sessionId]: {
              id: sessionId,
              started_at: Date.now(),
              last_activity: Date.now(),
              messages: [],
            },
          },
          currentSessionId: sessionId,
        }));
        return sessionId;
      },

      setCurrentSession: (id) => set({ currentSessionId: id }),

      addMessage: (sessionId, message) => {
        const messageId = generateId("msg");
        set((state) => {
          const session = state.sessions[sessionId];
          if (!session) return state;
          const newMessage: ChatMessage = {
            id: messageId,
            timestamp: Date.now(),
            ...message,
          };
          return {
            sessions: {
              ...state.sessions,
              [sessionId]: {
                ...session,
                messages: [...session.messages, newMessage],
                last_activity: Date.now(),
              },
            },
          };
        });
        return messageId;
      },

      updateMessage: (sessionId, messageId, updates) => {
        set((state) => {
          const session = state.sessions[sessionId];
          if (!session) return state;
          return {
            sessions: {
              ...state.sessions,
              [sessionId]: {
                ...session,
                messages: session.messages.map((m) =>
                  m.id === messageId ? { ...m, ...updates } : m,
                ),
                last_activity: Date.now(),
              },
            },
          };
        });
      },

      appendToMessage: (sessionId, messageId, delta) => {
        set((state) => {
          const session = state.sessions[sessionId];
          if (!session) return state;
          return {
            sessions: {
              ...state.sessions,
              [sessionId]: {
                ...session,
                messages: session.messages.map((m) =>
                  m.id === messageId ? { ...m, content: m.content + delta } : m,
                ),
                last_activity: Date.now(),
              },
            },
          };
        });
      },

      deleteSession: (sessionId) => {
        set((state) => {
          const { [sessionId]: _, ...rest } = state.sessions;
          return {
            sessions: rest,
            currentSessionId:
              state.currentSessionId === sessionId ? null : state.currentSessionId,
          };
        });
      },

      clearHistory: (sessionId) => {
        set((state) => {
          const session = state.sessions[sessionId];
          if (!session) return state;
          return {
            sessions: {
              ...state.sessions,
              [sessionId]: { ...session, messages: [] },
            },
          };
        });
      },

      setStreaming: (streaming, messageId) => {
        set({ isStreaming: streaming, streamingMessageId: messageId || null });
      },

      setSelectedAgent: (agent) => set({ selectedAgent: agent }),

      getCurrentSession: () => {
        const { sessions, currentSessionId } = get();
        return currentSessionId ? sessions[currentSessionId] : null;
      },

      getCurrentMessages: () => {
        const session = get().getCurrentSession();
        return session?.messages || [];
      },
    }),
    {
      name: "ai-consultant-chat",
      storage: createJSONStorage(() => localStorage),
      partialize: (state) => ({
        sessions: state.sessions,
        currentSessionId: state.currentSessionId,
        selectedAgent: state.selectedAgent,
      }),
    },
  ),
);
