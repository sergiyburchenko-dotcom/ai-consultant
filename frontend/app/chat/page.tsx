"use client";

import { useState } from "react";
import { Header } from "@/components/layout/Header";
import { ChatContainer } from "@/components/chat/ChatContainer";
import { AvatarPlayer } from "@/components/avatar/AvatarPlayer";
import { useSettingsStore } from "@/lib/store/settings";
import { useChatStore } from "@/lib/store/chat";
import { cn } from "@/lib/utils";
import { MessageSquare, X } from "lucide-react";

export default function ChatPage() {
  const avatarEnabled = useSettingsStore((s) => s.avatarEnabled);
  const [showAvatar, setShowAvatar] = useState(avatarEnabled);
  const isStreaming = useChatStore((s) => s.isStreaming);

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
            <AvatarPlayer isSpeaking={isStreaming} />
          </div>
        )}

        {/* Mobile toggle */}
        <button
          onClick={() => setShowAvatar((s) => !s)}
          className="fixed bottom-20 right-4 z-30 flex h-12 w-12 items-center justify-center rounded-full bg-primary-600 text-white shadow-lg lg:hidden"
          aria-label="Toggle avatar"
        >
          {showAvatar ? <X className="h-5 w-5" /> : <MessageSquare className="h-5 w-5" />}
        </button>

        {showAvatar && (
          <div className="fixed inset-0 z-40 bg-black lg:hidden">
            <AvatarPlayer isSpeaking={isStreaming} />
          </div>
        )}
      </div>
    </div>
  );
}
