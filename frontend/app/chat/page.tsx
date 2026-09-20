"use client";

import { useEffect, useState } from "react";
import { Header } from "@/components/layout/Header";
import { ChatContainer } from "@/components/chat/ChatContainer";
import { AvatarPlayer } from "@/components/avatar/AvatarPlayer";
import { AvatarSelector } from "@/components/avatar/AvatarSelector";
import { useSettingsStore } from "@/lib/store/settings";
import { useAutoTts } from "@/hooks/useAutoTts";
import { cn } from "@/lib/utils";
import { MessageSquare, X, Settings } from "lucide-react";

export default function ChatPage() {
  const avatarEnabled = useSettingsStore((s) => s.avatarEnabled);
  // Mobile lands on chat (avatar fullscreen would trap small screens);
  // desktop keeps the sidebar when enabled.
  const [showAvatar, setShowAvatar] = useState(false);
  useEffect(() => {
    if (avatarEnabled && window.matchMedia("(min-width: 1024px)").matches) {
      setShowAvatar(true);
    }
  }, [avatarEnabled]);
  const [showSelector, setShowSelector] = useState(false);
  const { audioBlob, isSpeaking } = useAutoTts();

  return (
    <div className="flex h-screen flex-col">
      <Header />
      <div className="flex flex-1 overflow-hidden">
        {/* Main chat */}
        <div className="flex flex-1 flex-col bg-gray-50 dark:bg-gray-950">
          <ChatContainer />
        </div>

        {/* Avatar sidebar (desktop) */}
        {showAvatar && (
          <div
            className={cn(
              "hidden border-l border-gray-200 bg-black dark:border-gray-700",
              "lg:block",
              "w-[480px] flex-shrink-0",
            )}
          >
            <div className="relative h-full">
              <AvatarPlayer audioBlob={audioBlob} isSpeaking={isSpeaking} />
              <button
                onClick={() => setShowSelector((s) => !s)}
                className="absolute left-3 top-3 z-20 flex h-8 w-8 items-center justify-center rounded-full bg-black/50 text-white hover:bg-black/70"
                title="Вибрати аватар"
              >
                <Settings className="h-4 w-4" />
              </button>
              {showSelector && (
                <div className="absolute inset-x-3 top-14 bottom-3 z-20 overflow-y-auto rounded-lg bg-white p-3 shadow-xl dark:bg-gray-900">
                  <AvatarSelector />
                </div>
              )}
            </div>
          </div>
        )}

        {/* Mobile toggle */}
        <button
          onClick={() => setShowAvatar((s) => !s)}
          className="fixed bottom-20 right-4 z-50 flex h-12 w-12 items-center justify-center rounded-full bg-primary-600 text-white shadow-lg lg:hidden"
          aria-label="Toggle avatar"
        >
          {showAvatar ? <X className="h-5 w-5" /> : <MessageSquare className="h-5 w-5" />}
        </button>

        {showAvatar && (
          <div className="fixed inset-0 z-40 bg-black lg:hidden">
            <AvatarPlayer audioBlob={audioBlob} isSpeaking={isSpeaking} />
            <button
              onClick={() => setShowAvatar(false)}
              className="absolute right-3 top-3 z-50 flex h-10 w-10 items-center justify-center rounded-full bg-black/50 text-white hover:bg-black/70"
              aria-label="Закрити аватар"
            >
              <X className="h-5 w-5" />
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
