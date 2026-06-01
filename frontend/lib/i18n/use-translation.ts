// i18n hook
"use client";

import { useSettingsStore } from "@/lib/store/settings";
import { translations, type TranslationKey } from "./translations";

export function useTranslation() {
  const language = useSettingsStore((s) => s.language);
  const dict: TranslationKey = translations[language] as TranslationKey;

  function t(path: string): string {
    const parts = path.split(".");
    let current: unknown = dict;
    for (const part of parts) {
      if (current && typeof current === "object" && part in (current as Record<string, unknown>)) {
        current = (current as Record<string, unknown>)[part];
      } else {
        return path;
      }
    }
    return typeof current === "string" ? current : path;
  }

  return { t, language };
}
