"use client";

import { Mic, MicOff, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { useMicrophone } from "@/hooks/useMicrophone";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

interface VoiceInputProps {
  onTranscript: (text: string) => void;
  disabled?: boolean;
  language?: string;
  className?: string;
}

export function VoiceInput({ onTranscript, disabled, className }: VoiceInputProps) {
  const { t } = useTranslation();

  const { state, duration, audioLevel, start, stop } = useMicrophone({
    sampleRate: 16000,
    onStop: async (blob) => {
      try {
        const { sttApi } = await import("@/lib/api/stt");
        const result = await sttApi.transcribe(blob, "uk");
        if (result.text) {
          onTranscript(result.text);
        }
      } catch (err) {
        console.error("STT failed", err);
      }
    },
  });

  const handleClick = () => {
    if (state === "idle" || state === "error") {
      void start();
    } else if (state === "recording") {
      void stop();
    }
  };

  const formatDuration = (s: number) => {
    const mins = Math.floor(s / 60);
    const secs = s % 60;
    return `${mins}:${secs.toString().padStart(2, "0")}`;
  };

  const isRecording = state === "recording";
  const isProcessing = state === "processing";

  return (
    <div className={cn("flex items-center gap-2", className)}>
      {isRecording && (
        <div className="flex items-center gap-2 rounded-full bg-red-50 px-3 py-1 text-sm text-red-700 dark:bg-red-900/20 dark:text-red-300">
          <div className="h-2 w-2 animate-pulse rounded-full bg-red-500" />
          <span>{formatDuration(duration)}</span>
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
        </div>
      )}
      <Button
        type="button"
        variant={isRecording ? "danger" : "ghost"}
        size="icon"
        onClick={handleClick}
        disabled={disabled || isProcessing}
        aria-label={isRecording ? t("voice.stop") : t("voice.start")}
        className={cn(isRecording && "animate-pulse")}
      >
        {isProcessing ? (
          <Loader2 className="h-5 w-5 animate-spin" />
        ) : isRecording ? (
          <MicOff className="h-5 w-5" />
        ) : (
          <Mic className="h-5 w-5" />
        )}
      </Button>
    </div>
  );
}
