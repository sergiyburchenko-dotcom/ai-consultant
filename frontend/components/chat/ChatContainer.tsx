"use client";

import { useEffect } from "react";
import { useChat } from "@/hooks/useChat";
import { MessageList } from "./MessageList";
import { ChatInput } from "./ChatInput";
import { useTranslation } from "@/lib/i18n/use-translation";
import { useChatStore } from "@/lib/store/chat";
import { Button } from "@/components/ui/Button";
import { Trash2 } from "lucide-react";
import toast from "react-hot-toast";

interface ChatContainerProps {
  className?: string;
}

export function ChatContainer({ className }: ChatContainerProps) {
  const { t } = useTranslation();
  const { sendMessage, stop, clearChat, error, clearError } = useChat();
  const hasMessages = useChatStore((s) => {
    const session = s.currentSessionId ? s.sessions[s.currentSessionId] : null;
    return (session?.messages?.length ?? 0) > 0;
  });

  // Listen for suggested-question events
  useEffect(() => {
    const handler = (e: Event) => {
      const question = (e as CustomEvent<string>).detail;
      if (question) sendMessage(question);
    };
    window.addEventListener("suggested-question", handler);
    return () => window.removeEventListener("suggested-question", handler);
  }, [sendMessage]);

  useEffect(() => {
    if (error) {
      toast.error(error);
      clearError();
    }
  }, [error, clearError]);

  return (
    <div className="flex h-full flex-col">
      <div className="flex items-center justify-between border-b border-gray-200 px-4 py-2 dark:border-gray-700">
        <span className="text-sm font-medium text-gray-600 dark:text-gray-300">
          {t("chat.title") || "Чат"}
        </span>
        {hasMessages && (
          <Button
            type="button"
            variant="ghost"
            size="sm"
            onClick={() => {
              clearChat();
              toast.success(t("chat.cleared") || "Чат очищено");
            }}
            className="text-gray-500 hover:text-red-600 dark:text-gray-400 dark:hover:text-red-400"
          >
            <Trash2 className="mr-1 h-4 w-4" />
            {t("chat.clear") || "Очистити чат"}
          </Button>
        )}
      </div>
      <MessageList />
      <div className="border-t border-gray-200 bg-white p-4 dark:border-gray-700 dark:bg-gray-900">
        <ChatInput onSend={sendMessage} onStop={stop} />
      </div>
    </div>
  );
}
