"use client";

import { useState, useRef, useEffect, KeyboardEvent } from "react";
import { Send, Square, Zap } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { VoiceInput } from "./VoiceInput";
import { VoiceStreamInput } from "./VoiceStreamInput";
import { useChatStore } from "@/lib/store/chat";
import { useSettingsStore } from "@/lib/store/settings";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

interface ChatInputProps {
  onSend: (message: string) => void;
  onStop?: () => void;
  disabled?: boolean;
  className?: string;
}

const MAX_LENGTH = 2000;

export function ChatInput({ onSend, onStop, disabled, className }: ChatInputProps) {
  const { t } = useTranslation();
  const isStreaming = useChatStore((s) => s.isStreaming);
  const voiceInputEnabled = useSettingsStore((s) => s.voiceInputEnabled);

  const [text, setText] = useState("");
  const [streamingMode, setStreamingMode] = useState(false);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    const ta = textareaRef.current;
    if (!ta) return;
    ta.style.height = "auto";
    ta.style.height = `${Math.min(ta.scrollHeight, 200)}px`;
  }, [text]);

  const handleSend = () => {
    const trimmed = text.trim();
    if (!trimmed || disabled) return;
    onSend(trimmed);
    setText("");
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      if (isStreaming) {
        onStop?.();
      } else {
        handleSend();
      }
    }
  };

  const handleVoiceTranscript = (transcript: string) => {
    if (transcript.trim()) {
      onSend(transcript.trim());
    }
  };

  return (
    <div
      className={cn(
        "flex items-end gap-2 rounded-2xl border border-gray-200 bg-white p-2 shadow-sm",
        "dark:border-gray-700 dark:bg-gray-800",
        className,
      )}
    >
      {voiceInputEnabled && !streamingMode && (
        <VoiceInput onTranscript={handleVoiceTranscript} disabled={disabled || isStreaming} />
      )}

      {voiceInputEnabled && streamingMode && (
        <VoiceStreamInput onSend={onSend} disabled={disabled || isStreaming} />
      )}

      {voiceInputEnabled && (
        <Button
          type="button"
          variant="ghost"
          size="icon"
          onClick={() => setStreamingMode(!streamingMode)}
          className={cn(
            "h-8 w-8 shrink-0",
            streamingMode && "text-blue-600 dark:text-blue-400",
          )}
          title={streamingMode ? "Перемкнути на натискання" : "Перемкнути на стрімінг"}
        >
          <Zap className="h-4 w-4" />
        </Button>
      )}

      <textarea
        ref={textareaRef}
        value={text}
        onChange={(e) => setText(e.target.value.slice(0, MAX_LENGTH))}
        onKeyDown={handleKeyDown}
        placeholder={t("chat.placeholder")}
        rows={1}
        disabled={disabled}
        className={cn(
          "flex-1 resize-none bg-transparent px-2 py-2 text-sm",
          "placeholder:text-gray-400 focus:outline-none",
          "dark:text-gray-100 dark:placeholder:text-gray-500",
          "disabled:cursor-not-allowed disabled:opacity-50",
        )}
        style={{ maxHeight: "200px" }}
      />

      <div className="flex items-center gap-1">
        {text.length > 0 && (
          <span className="text-xs text-gray-400">
            {text.length}/{MAX_LENGTH}
          </span>
        )}

        {isStreaming ? (
          <Button
            type="button"
            variant="danger"
            size="icon"
            onClick={onStop}
            aria-label={t("common.cancel")}
          >
            <Square className="h-4 w-4" />
          </Button>
        ) : (
          <Button
            type="button"
            variant="primary"
            size="icon"
            onClick={handleSend}
            disabled={!text.trim() || disabled}
            aria-label={t("common.send")}
          >
            <Send className="h-4 w-4" />
          </Button>
        )}
      </div>
    </div>
  );
}
