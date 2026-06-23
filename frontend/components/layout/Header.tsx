"use client";

import Link from "next/link";
import { Settings, MessageSquare, Plus, Menu, Trash2 } from "lucide-react";
import { useState } from "react";
import { useChatStore } from "@/lib/store/chat";
import { Button } from "@/components/ui/Button";
import { cn, formatTime } from "@/lib/utils";
import toast from "react-hot-toast";

export function Header() {
  const sessions = useChatStore((s) => Object.values(s.sessions));
  const currentSessionId = useChatStore((s) => s.currentSessionId);
  const setCurrentSession = useChatStore((s) => s.setCurrentSession);
  const createSession = useChatStore((s) => s.createSession);
  const deleteSession = useChatStore((s) => s.deleteSession);
  const clearHistory = useChatStore((s) => s.clearHistory);
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const hasMessages = useChatStore((s) => {
    const session = s.currentSessionId ? s.sessions[s.currentSessionId] : null;
    return (session?.messages?.length ?? 0) > 0;
  });

  return (
    <>
      <header className="flex h-14 items-center justify-between border-b border-gray-200 bg-white px-4 dark:border-gray-700 dark:bg-gray-900">
        <div className="flex items-center gap-3">
          <Button variant="ghost" size="icon" onClick={() => setSidebarOpen(!sidebarOpen)} className="lg:hidden">
            <Menu className="h-5 w-5" />
          </Button>
          <Link href="/" className="flex items-center gap-2">
            <div className="h-8 w-8 rounded-lg bg-primary-600" />
            <h1 className="text-lg font-semibold">AI Консультант</h1>
          </Link>
        </div>
        <div className="flex items-center gap-1">
          {hasMessages && (
            <Button
              variant="ghost"
              size="sm"
              onClick={() => {
                if (currentSessionId) {
                  clearHistory(currentSessionId);
                  toast.success("Чат очищено");
                }
              }}
              className="gap-1 text-gray-500 hover:text-red-600 dark:text-gray-400 dark:hover:text-red-400"
            >
              <Trash2 className="h-4 w-4" />
              <span className="hidden sm:inline">Очистити</span>
            </Button>
          )}
          <Link href="/chat">
            <Button variant="ghost" size="sm" className="gap-1">
              <MessageSquare className="h-4 w-4" />
              <span className="hidden sm:inline">Чат</span>
            </Button>
          </Link>
          <Link href="/settings">
            <Button variant="ghost" size="icon" aria-label="Settings">
              <Settings className="h-5 w-5" />
            </Button>
          </Link>
        </div>
      </header>

      {/* Mobile sidebar */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/50 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}
      <aside
        className={cn(
          "fixed bottom-0 left-0 top-14 z-50 w-72 transform border-r border-gray-200 bg-white transition-transform",
          "dark:border-gray-700 dark:bg-gray-900 lg:hidden",
          sidebarOpen ? "translate-x-0" : "-translate-x-full",
        )}
      >
        <SessionList
          sessions={sessions}
          currentSessionId={currentSessionId}
          hasMessages={hasMessages}
          onSelect={(id) => {
            setCurrentSession(id);
            setSidebarOpen(false);
          }}
          onCreate={() => {
            createSession();
            setSidebarOpen(false);
          }}
          onDelete={deleteSession}
          onClear={() => {
            if (currentSessionId) {
              clearHistory(currentSessionId);
              toast.success("Чат очищено");
            }
          }}
        />
      </aside>
    </>
  );
}

function SessionList({
  sessions,
  currentSessionId,
  hasMessages,
  onSelect,
  onCreate,
  onDelete,
  onClear,
}: {
  sessions: { id: string; last_activity: number; messages: { content: string }[] }[];
  currentSessionId: string | null;
  hasMessages: boolean;
  onSelect: (id: string) => void;
  onCreate: () => void;
  onDelete: (id: string) => void;
  onClear: () => void;
}) {
  return (
    <div className="flex h-full flex-col">
      <div className="border-b border-gray-200 p-3 dark:border-gray-700">
        <div className="flex gap-2">
          <Button onClick={onCreate} fullWidth className="gap-2">
            <Plus className="h-4 w-4" />
            Новий чат
          </Button>
          {hasMessages && (
            <Button
              variant="ghost"
              size="icon"
              onClick={onClear}
              className="shrink-0 text-gray-500 hover:text-red-600 dark:text-gray-400 dark:hover:text-red-400"
              title="Очистити чат"
            >
              <Trash2 className="h-4 w-4" />
            </Button>
          )}
        </div>
      </div>
      <div className="flex-1 overflow-y-auto p-2">
        {sessions.length === 0 ? (
          <p className="px-2 py-4 text-center text-sm text-gray-400">Немає розмов</p>
        ) : (
          sessions
            .sort((a, b) => b.last_activity - a.last_activity)
            .map((s) => (
              <button
                key={s.id}
                onClick={() => onSelect(s.id)}
                className={cn(
                  "group flex w-full items-center justify-between gap-2 rounded-lg px-3 py-2 text-left text-sm transition-colors",
                  "hover:bg-gray-100 dark:hover:bg-gray-800",
                  currentSessionId === s.id && "bg-primary-50 dark:bg-primary-900/20",
                )}
              >
                <div className="flex-1 overflow-hidden">
                  <div className="truncate font-medium">
                    {s.messages[0]?.content.slice(0, 40) || "Нова розмова"}
                  </div>
                  <div className="text-xs text-gray-400">{formatTime(s.last_activity)}</div>
                </div>
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    onDelete(s.id);
                  }}
                  className="opacity-0 transition-opacity hover:text-red-500 group-hover:opacity-100"
                  aria-label="Delete"
                >
                  ×
                </button>
              </button>
            ))
        )}
      </div>
    </div>
  );
}
