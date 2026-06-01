"use client";

import Link from "next/link";
import { Sparkles, MessageCircle, BookOpen, Briefcase, FileText, Home, Mic } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Header } from "@/components/layout/Header";
import { useTranslation } from "@/lib/i18n/use-translation";

const FEATURES = [
  { icon: MessageCircle, key: "faq", color: "text-blue-600 bg-blue-100 dark:bg-blue-900/30" },
  { icon: BookOpen, key: "admission", color: "text-green-600 bg-green-100 dark:bg-green-900/30" },
  { icon: Home, key: "faculty", color: "text-purple-600 bg-purple-100 dark:bg-purple-900/30" },
  { icon: Briefcase, key: "career", color: "text-orange-600 bg-orange-100 dark:bg-orange-900/30" },
  { icon: FileText, key: "documents", color: "text-pink-600 bg-pink-100 dark:bg-pink-900/30" },
  { icon: Mic, key: "avatar", color: "text-cyan-600 bg-cyan-100 dark:bg-cyan-900/30" },
];

export default function HomePage() {
  const { t } = useTranslation();

  return (
    <div className="flex min-h-screen flex-col">
      <Header />
      <main className="flex flex-1 flex-col items-center justify-center px-4 py-12">
        <div className="max-w-4xl text-center">
          <div className="mx-auto mb-6 flex h-20 w-20 items-center justify-center rounded-2xl bg-primary-600 shadow-lg">
            <Sparkles className="h-10 w-10 text-white" />
          </div>

          <h1 className="text-4xl font-bold tracking-tight text-gray-900 sm:text-5xl dark:text-white">
            {t("home.title")}
          </h1>
          <p className="mx-auto mt-4 max-w-2xl text-lg text-gray-600 dark:text-gray-300">
            {t("home.subtitle")}
          </p>

          <div className="mt-8 flex justify-center gap-3">
            <Link href="/chat">
              <Button size="lg" className="gap-2">
                <MessageCircle className="h-5 w-5" />
                {t("home.startChat")}
              </Button>
            </Link>
          </div>

          <div className="mt-16">
            <h2 className="text-2xl font-semibold text-gray-900 dark:text-white">
              {t("home.features.title")}
            </h2>

            <div className="mt-8 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {FEATURES.map(({ icon: Icon, key, color }) => (
                <div
                  key={key}
                  className="group flex items-start gap-4 rounded-xl border border-gray-200 bg-white p-5 text-left shadow-sm transition-shadow hover:shadow-md dark:border-gray-700 dark:bg-gray-800"
                >
                  <div className={`flex h-10 w-10 flex-shrink-0 items-center justify-center rounded-lg ${color}`}>
                    <Icon className="h-5 w-5" />
                  </div>
                  <p className="text-sm text-gray-700 dark:text-gray-300">
                    {t(`home.features.${key}`)}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </main>

      <footer className="border-t border-gray-200 px-4 py-6 text-center text-sm text-gray-500 dark:border-gray-700">
        © 2026 University AI Lab. {t("common.appName")}.
      </footer>
    </div>
  );
}
