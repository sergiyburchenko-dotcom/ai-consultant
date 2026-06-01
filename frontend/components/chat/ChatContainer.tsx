"use client";

import { useEffect, useState } from "react";
import { useChat } from "@/hooks/useChat";
import { MessageList } from "./MessageList";
import { ChatInput } from "./ChatInput";
import { useTranslation } from "@/lib/i18n/use-translation";
import toast from "react-hot-toast";

interface ChatContainerProps {
  className?: string;
}

export function ChatContainer({ className }: ChatContainerProps) {
  const { t } = useTranslation();
  const { sendMessage, stop, error, clearError } = useChat();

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
      <MessageList />
      <div className="border-t border-gray-200 bg-white p-4 dark:border-gray-700 dark:bg-gray-900">
        <ChatInput onSend={sendMessage} onStop={stop} />
      </div>
    </div>
  );
}
