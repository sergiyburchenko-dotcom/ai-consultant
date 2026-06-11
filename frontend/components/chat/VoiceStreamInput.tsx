"use client";

import { Mic, MicOff, Loader2, Volume2 } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { useRealTimeChat } from "@/hooks/useRealTimeChat";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

interface VoiceStreamInputProps {
  disabled?: boolean;
  className?: string;
}

export function VoiceStreamInput({ disabled, className }: VoiceStreamInputProps) {
  const { t } = useTranslation();

  const {
    micState,
    audioLevel,
    micPartialText,
    duration,
    startMic,
    stopMic,
    isResponding,
    botPartialText,
    error,
    stopResponse,
  } = useRealTimeChat();

  const isListening = micState === "listening";
  const isConnecting = micState === "connecting";
  const isProcessing = micState === "processing";

  const handleClick = () => {
    if (isListening) {
      stopMic();
    } else if (micState === "idle" || micState === "error") {
      void startMic();
    } else if (isResponding) {
      stopResponse();
    }
  };

  const formatDuration = (s: number) => {
    const mins = Math.floor(s / 60);
    const secs = s % 60;
    return `${mins}:${secs.toString().padStart(2, "0")}`;
  };

  // Active state: listening or responding
  const isActive = isListening || isResponding;

  return (
    <div className={cn("flex flex-col items-center gap-2", className)}>
      {/* Status bar */}
      {(isListening || isResponding) && (
        <div
          className={cn(
            "flex items-center gap-3 rounded-xl px-4 py-2 text-sm transition-all",
            isListening
              ? "bg-blue-50 text-blue-700 dark:bg-blue-900/20 dark:text-blue-300"
              : "bg-green-50 text-green-700 dark:bg-green-900/20 dark:text-green-300",
          )}
        >
          {isListening ? (
            <>
              <div className="h-2 w-2 animate-pulse rounded-full bg-blue-500" />
              <span className="font-mono">{formatDuration(duration)}</span>
              {/* Audio level bars */}
              <div className="flex h-4 items-end gap-0.5">
                {[...Array(7)].map((_, i) => (
                  <div
                    key={i}
                    className={cn(
                      "w-1 origin-bottom rounded-sm transition-transform",
                      audioLevel > 0.1 ? "bg-blue-500" : "bg-blue-300",
                    )}
                    style={{
                      height: "16px",
                      transform: `scaleY(${0.15 + audioLevel * (1 - Math.abs(3.5 - i) * 0.15)})`,
                    }}
                  />
                ))}
              </div>
              {/* Partial text */}
              {micPartialText && (
                <span className="max-w-[200px] truncate text-xs italic opacity-70">
                  {micPartialText}
                </span>
              )}
            </>
          ) : (
            <>
              <Volume2 className="h-4 w-4 animate-pulse" />
              <span className="text-xs">Бот відповідає...</span>
            </>
          )}
        </div>
      )}

      {/* Error */}
      {error && (
        <div className="rounded-lg bg-red-50 px-3 py-1 text-xs text-red-600 dark:bg-red-900/20 dark:text-red-400">
          {error}
        </div>
      )}

      {/* Main button */}
      <Button
        type="button"
        variant={isActive ? "danger" : "default"}
        size="lg"
        onClick={handleClick}
        disabled={disabled || isProcessing || isConnecting}
        className={cn(
          "h-14 w-14 rounded-full p-0 transition-all",
          isActive && "animate-pulse shadow-lg",
          isListening && "bg-blue-600 hover:bg-blue-700",
        )}
        aria-label={isListening ? t("voice.stop") : t("voice.start")}
      >
        {isProcessing || isConnecting ? (
          <Loader2 className="h-6 w-6 animate-spin" />
        ) : isListening ? (
          <MicOff className="h-6 w-6" />
        ) : (
          <Mic className="h-6 w-6" />
        )}
      </Button>

      {/* Bot partial text */}
      {isResponding && botPartialText && (
        <div className="max-h-20 overflow-y-auto rounded-lg bg-muted/50 px-3 py-2 text-xs text-muted-foreground">
          {botPartialText}
        </div>
      )}
    </div>
  );
}
