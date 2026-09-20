"use client";

import { useState } from "react";
import { Mic, MicOff, Loader2, Volume2 } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { useStreamingMic, type SpeechSegment } from "@/hooks/useStreamingMic";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

interface VoiceStreamInputProps {
  onSend: (text: string) => void;
  disabled?: boolean;
  className?: string;
}

export function VoiceStreamInput({ onSend, disabled, className }: VoiceStreamInputProps) {
  const { t } = useTranslation();

  const [micError, setMicError] = useState<string | null>(null);

  const {
    state: micState,
    audioLevel,
    partialText,
    duration,
    start,
    stop,
  } = useStreamingMic({
    onSpeechSegment: (segment: SpeechSegment) => {
      if (segment.isFinal && segment.text.trim()) {
        onSend(segment.text.trim());
      }
    },
    onError: (err: Error) => {
      setMicError(err.message);
    },
    onStateChange: (s) => {
      if (s === "listening") setMicError(null);
    },
  });

  const isListening = micState === "listening";
  const isConnecting = micState === "connecting";
  const isProcessing = micState === "processing";
  const isActive = isListening;

  const handleClick = () => {
    if (isListening) {
      stop();
    } else if (micState === "idle" || micState === "error") {
      void start();
    }
  };

  const formatDuration = (s: number) => {
    const mins = Math.floor(s / 60);
    const secs = s % 60;
    return `${mins}:${secs.toString().padStart(2, "0")}`;
  };

  return (
    <div className={cn("flex items-center gap-2", className)}>
      {isListening && (
        <div className="flex items-center gap-2 rounded-full bg-red-50 px-3 py-1 text-sm text-red-700 dark:bg-red-900/20 dark:text-red-300">
          <div className="h-2 w-2 animate-pulse rounded-full bg-red-500" />
          <span className="font-mono">{formatDuration(duration)}</span>
          <div className="flex h-3 items-end gap-0.5">
            {[...Array(5)].map((_, i) => (
              <div
                key={i}
                className="w-0.5 origin-bottom rounded bg-red-500 transition-transform"
                style={{
                  transform: `scaleY(${0.3 + audioLevel * (1 - Math.abs(2.5 - i) * 0.2)})`,
                }}
              />
            ))}
          </div>
          {partialText && (
            <span className="max-w-[200px] truncate text-xs italic opacity-70">
              {partialText}
            </span>
          )}
        </div>
      )}
      <Button
        type="button"
        variant={isActive ? "danger" : "ghost"}
        size="icon"
        onClick={handleClick}
        disabled={disabled || isProcessing || isConnecting}
        aria-label={isListening ? t("voice.stop") : t("voice.start")}
        className={cn(isActive && "animate-pulse")}
        title={micError || undefined}
      >
        {isProcessing || isConnecting ? (
          <Loader2 className="h-5 w-5 animate-spin" />
        ) : isListening ? (
          <MicOff className="h-5 w-5" />
        ) : (
          <Mic className="h-5 w-5" />
        )}
      </Button>
      {micError && !isListening && (
        <span className="max-w-[220px] text-xs text-red-600 dark:text-red-400">
          {micError}
        </span>
      )}
    </div>
  );
}
