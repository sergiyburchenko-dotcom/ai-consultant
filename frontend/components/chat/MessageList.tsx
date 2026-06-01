"use client";

import { useEffect, useRef } from "react";
import { useChatStore } from "@/lib/store/chat";
import { MessageItem } from "./MessageItem";
import { Sparkles, Loader2 } from "lucide-react";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

const SUGGESTED_QUESTIONS = [
  "Скільки коштує навчання?",
  "Які документи потрібні для вступу?",
  "Які є факультети?",
  "Яка зарплата випускників?",
];

export function MessageList() {
  const { t } = useTranslation();
  const messages = useChatStore((s) => s.getCurrentMessages());
  const isStreaming = useChatStore((s) => s.isStreaming);
  const sendMessage = useChatStore.getState; // get actions

  const listRef = useRef<HTMLDivElement>(null);

  // Auto-scroll
  useEffect(() => {
    if (listRef.current) {
      listRef.current.scrollTop = listRef.current.scrollHeight;
    }
  }, [messages, isStreaming]);

  const isEmpty = messages.length === 0;

  if (isEmpty) {
    return (
      <div className="flex flex-1 flex-col items-center justify-center gap-6 p-8 text-center">
        <div className="rounded-full bg-primary-100 p-4 dark:bg-primary-900/30">
          <Sparkles className="h-8 w-8 text-primary-600" />
        </div>
        <div>
          <h2 className="text-xl font-semibold text-gray-900 dark:text-gray-100">
            {t("home.title")}
          </h2>
          <p className="mt-1 text-sm text-gray-500">{t("home.subtitle")}</p>
        </div>

        <div className="grid w-full max-w-2xl grid-cols-1 gap-2 sm:grid-cols-2">
          {SUGGESTED_QUESTIONS.map((q) => (
            <SuggestedQuestion key={q} question={q} />
          ))}
        </div>
      </div>
    );
  }

  return (
    <div ref={listRef} className="flex-1 overflow-y-auto py-2">
      {messages.map((msg) => (
        <MessageItem key={msg.id} message={msg} />
      ))}

      {isStreaming && (
        <div className="flex animate-fade-in gap-3 px-4 py-3">
          <div className="flex h-8 w-8 items-center justify-center rounded-full bg-gray-200 dark:bg-gray-700">
            <Loader2 className="h-4 w-4 animate-spin text-gray-500" />
          </div>
          <div className="rounded-2xl rounded-tl-sm bg-gray-100 px-4 py-2.5 text-sm text-gray-500 dark:bg-gray-700">
            {t("chat.thinking")}
          </div>
        </div>
      )}
    </div>
  );
}

function SuggestedQuestion({ question }: { question: string }) {
  const { t } = useTranslation();
  const [text, setText] = useState("");

  return (
    <button
      onClick={() => {
        const event = new CustomEvent("suggested-question", { detail: question });
        window.dispatchEvent(event);
      }}
      className={cn(
        "rounded-xl border border-gray-200 bg-white px-4 py-3 text-left text-sm",
        "transition-colors hover:border-primary-300 hover:bg-primary-50",
        "dark:border-gray-700 dark:bg-gray-800 dark:hover:bg-primary-900/20",
      )}
    >
      {question}
    </button>
  );
}
