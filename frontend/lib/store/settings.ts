// Settings store
import { create } from "zustand";
import { persist, createJSONStorage } from "zustand/middleware";

export type Theme = "light" | "dark" | "system";
export type Language = "uk" | "en";

interface SettingsState {
  theme: Theme;
  language: Language;
  ttsEnabled: boolean;
  avatarEnabled: boolean;
  voiceInputEnabled: boolean;
  ttsVoice: "uk_ua_001" | "uk_ua_002";
  ttsSpeed: number;
  selectedAvatarId: string;
  streamResponses: boolean;
  showTimestamps: boolean;

  setTheme: (theme: Theme) => void;
  setLanguage: (lang: Language) => void;
  toggleTts: () => void;
  toggleAvatar: () => void;
  toggleVoiceInput: () => void;
  setTtsVoice: (voice: "uk_ua_001" | "uk_ua_002") => void;
  setTtsSpeed: (speed: number) => void;
  setSelectedAvatar: (id: string) => void;
  toggleStreaming: () => void;
  toggleTimestamps: () => void;
}

export const useSettingsStore = create<SettingsState>()(
  persist(
    (set) => ({
      theme: "light",
      language: "uk",
      ttsEnabled: true,
      avatarEnabled: true,
      voiceInputEnabled: true,
      ttsVoice: "uk_ua_001",
      ttsSpeed: 1.0,
      selectedAvatarId: process.env.NEXT_PUBLIC_DEFAULT_AVATAR || "vrm:default_avatar",
      streamResponses: true,
      showTimestamps: true,

      setTheme: (theme) => set({ theme }),
      setLanguage: (language) => set({ language }),
      toggleTts: () => set((s) => ({ ttsEnabled: !s.ttsEnabled })),
      toggleAvatar: () => set((s) => ({ avatarEnabled: !s.avatarEnabled })),
      toggleVoiceInput: () => set((s) => ({ voiceInputEnabled: !s.voiceInputEnabled })),
      setTtsVoice: (voice) => set({ ttsVoice: voice }),
      setTtsSpeed: (speed) => set({ ttsSpeed: speed }),
      setSelectedAvatar: (id) => set({ selectedAvatarId: id }),
      toggleStreaming: () => set((s) => ({ streamResponses: !s.streamResponses })),
      toggleTimestamps: () => set((s) => ({ showTimestamps: !s.showTimestamps })),
    }),
    {
      name: "ai-consultant-settings",
      storage: createJSONStorage(() => localStorage),
    },
  ),
);
