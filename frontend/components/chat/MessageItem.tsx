"use client";

import { useState } from "react";
import { useChatStore } from "@/lib/store/chat";
import { useSettingsStore } from "@/lib/store/settings";
import { useAudioPlayback } from "@/hooks/useAudioPlayback";
import { ttsApi } from "@/lib/api/tts";
import { Volume2, Bot, User, Loader2 } from "lucide-react";
import { cn, formatTime } from "@/lib/utils";
import { useTranslation } from "@/lib/i18n/use-translation";

interface MessageItemProps {
  message: {
    id: string;
    role: "user" | "assistant" | "system";
    content: string;
    timestamp: number;
    metadata?: {
      agent?: string;
      confidence?: number;
      audio_url?: string;
      avatar_video_url?: string;
    };
  };
}

export function MessageItem({ message }: MessageItemProps) {
  const { t } = useTranslation();
  const showTimestamps = useSettingsStore((s) => s.showTimestamps);
  const ttsEnabled = useSettingsStore((s) => s.ttsEnabled);
  const ttsVoice = useSettingsStore((s) => s.ttsVoice);
  const ttsSpeed = useSettingsStore((s) => s.ttsSpeed);

  const [isSynthesizing, setIsSynthesizing] = useState(false);
  const { play, isPlaying, stop } = useAudioPlayback();

  const isUser = message.role === "user";
  const isAssistant = message.role === "assistant";

  const handlePlayTts = async () => {
    if (isPlaying) {
      stop();
      return;
    }

    setIsSynthesizing(true);
    try {
      const blob = await ttsApi.synthesize({
        text: message.content,
        speaker: ttsVoice,
        speed: ttsSpeed,
        format: "mp3",
      });
      await play(blob);
    } catch (e) {
      console.error("TTS failed", e);
    } finally {
      setIsSynthesizing(false);
    }
  };

  return (
    <div
      className={cn(
        "flex animate-fade-in gap-3 px-4 py-3",
        isUser && "flex-row-reverse",
      )}
    >
      <div
        className={cn(
          "flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-full",
          isUser ? "bg-primary-600 text-white" : "bg-gray-200 text-gray-700 dark:bg-gray-700 dark:text-gray-200",
        )}
      >
        {isUser ? <User className="h-4 w-4" /> : <Bot className="h-4 w-4" />}
      </div>

      <div className={cn("flex max-w-[80%] flex-col", isUser && "items-end")}>
        {isAssistant && message.metadata?.agent && (
          <div className="mb-1 text-xs text-gray-500">
            {t("chat.agent")}: <span className="font-medium">{message.metadata.agent}</span>
            {message.metadata.confidence !== undefined && (
              <span className="ml-2 text-gray-400">
                ({Math.round(message.metadata.confidence * 100)}%)
              </span>
            )}
          </div>
        )}

        <div
          className={cn(
            "rounded-2xl px-4 py-2.5 text-sm leading-relaxed",
            isUser
              ? "rounded-tr-sm bg-primary-600 text-white"
              : "rounded-tl-sm bg-gray-100 text-gray-900 dark:bg-gray-700 dark:text-gray-100",
          )}
        >
          <div className="whitespace-pre-wrap break-words">
            {message.content || (isAssistant && <span className="text-gray-400">...</span>)}
          </div>
        </div>

        <div className={cn("mt-1 flex items-center gap-2 text-xs text-gray-400", isUser && "flex-row-reverse")}>
          {showTimestamps && <span>{formatTime(message.timestamp)}</span>}

          {isAssistant && ttsEnabled && message.content && (
            <button
              onClick={handlePlayTts}
              disabled={isSynthesizing}
              className="flex items-center gap-1 rounded px-1.5 py-0.5 text-gray-500 hover:bg-gray-100 disabled:opacity-50 dark:hover:bg-gray-700"
              aria-label={t("avatar.unmute")}
            >
              {isSynthesizing ? (
                <Loader2 className="h-3 w-3 animate-spin" />
              ) : (
                <Volume2 className="h-3 w-3" />
              )}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
