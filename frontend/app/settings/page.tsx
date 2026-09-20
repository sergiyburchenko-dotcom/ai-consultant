"use client";

import { Header } from "@/components/layout/Header";
import { useSettingsStore } from "@/lib/store/settings";
import { Card, CardBody, CardHeader } from "@/components/ui/Card";
import { useTranslation } from "@/lib/i18n/use-translation";
import { AvatarSelector } from "@/components/avatar/AvatarSelector";

export default function SettingsPage() {
  const { t } = useTranslation();
  const settings = useSettingsStore();

  return (
    <div className="flex h-screen flex-col">
      <Header />
      <main className="flex-1 overflow-y-auto bg-gray-50 p-4 dark:bg-gray-950">
        <div className="mx-auto max-w-2xl space-y-4">
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">{t("settings.title")}</h1>

          {/* Appearance */}
          <Card>
            <CardHeader>
              <h2 className="text-sm font-semibold">{t("settings.appearance")}</h2>
            </CardHeader>
            <CardBody className="space-y-4">
              <div>
                <label className="mb-1 block text-sm font-medium">{t("settings.theme")}</label>
                <div className="flex gap-2">
                  {(["light", "dark", "system"] as const).map((theme) => (
                    <button
                      key={theme}
                      onClick={() => settings.setTheme(theme)}
                      className={`rounded-lg border px-4 py-2 text-sm ${
                        settings.theme === theme
                          ? "border-primary-500 bg-primary-50 text-primary-700 dark:bg-primary-900/30"
                          : "border-gray-200 dark:border-gray-700"
                      }`}
                    >
                      {t(`settings.theme${theme.charAt(0).toUpperCase() + theme.slice(1)}`)}
                    </button>
                  ))}
                </div>
              </div>

              <div>
                <label className="mb-1 block text-sm font-medium">{t("settings.language")}</label>
                <div className="flex gap-2">
                  {(["uk", "en"] as const).map((lang) => (
                    <button
                      key={lang}
                      onClick={() => settings.setLanguage(lang)}
                      className={`rounded-lg border px-4 py-2 text-sm ${
                        settings.language === lang
                          ? "border-primary-500 bg-primary-50 text-primary-700 dark:bg-primary-900/30"
                          : "border-gray-200 dark:border-gray-700"
                      }`}
                    >
                      {lang === "uk" ? "Українська" : "English"}
                    </button>
                  ))}
                </div>
              </div>
            </CardBody>
          </Card>

          {/* Audio */}
          <Card>
            <CardHeader>
              <h2 className="text-sm font-semibold">{t("settings.audio")}</h2>
            </CardHeader>
            <CardBody className="space-y-4">
              <SettingRow
                label={t("settings.enableTts")}
                checked={settings.ttsEnabled}
                onChange={settings.toggleTts}
              />
              <div>
                <label className="mb-1 block text-sm font-medium">{t("settings.ttsVoice")}</label>
                <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
                  {[
                    { id: "uk_ua_001", label: "Оксана", sub: "Українська \u2764" },
                    { id: "uk_ua_002", label: "Богдан", sub: "Українська" },
                    { id: "ru_ru_001", label: "Алёна", sub: "Русский \u2764" },
                    { id: "ru_ru_002", label: "Дмитрий", sub: "Русский" },
                    { id: "en_en_001", label: "Emma", sub: "English \u2764" },
                    { id: "en_en_002", label: "John", sub: "English" },
                  ].map((v) => (
                    <button
                      key={v.id}
                      onClick={() => settings.setTtsVoice(v.id)}
                      className={`rounded-lg border px-3 py-2 text-left text-sm ${
                        settings.ttsVoice === v.id
                          ? "border-primary-500 bg-primary-50 text-primary-700 dark:bg-primary-900/30"
                          : "border-gray-200 dark:border-gray-700"
                      }`}
                    >
                      <div className="font-medium">{v.label}</div>
                      <div className="text-xs text-gray-500">{v.sub}</div>
                    </button>
                  ))}
                </div>
              </div>

              <div>
                <label className="mb-1 flex justify-between text-sm font-medium">
                  <span>{t("settings.ttsSpeed")}</span>
                  <span className="text-gray-500">{settings.ttsSpeed.toFixed(1)}x</span>
                </label>
                <input
                  type="range"
                  min="0.5"
                  max="2"
                  step="0.1"
                  value={settings.ttsSpeed}
                  onChange={(e) => settings.setTtsSpeed(parseFloat(e.target.value))}
                  className="w-full"
                />
              </div>
            </CardBody>
          </Card>

          {/* Avatar */}
          <Card>
            <CardHeader>
              <h2 className="text-sm font-semibold">{t("settings.avatar")}</h2>
            </CardHeader>
            <CardBody className="space-y-4">
              <SettingRow
                label={t("settings.enableAvatar")}
                checked={settings.avatarEnabled}
                onChange={settings.toggleAvatar}
              />
              <AvatarSelector />
            </CardBody>
          </Card>

          {/* Voice input */}
          <Card>
            <CardHeader>
              <h2 className="text-sm font-semibold">{t("settings.voiceInput")}</h2>
            </CardHeader>
            <CardBody>
              <SettingRow
                label={t("settings.enableVoiceInput")}
                checked={settings.voiceInputEnabled}
                onChange={settings.toggleVoiceInput}
              />
            </CardBody>
          </Card>

          {/* Behavior */}
          <Card>
            <CardHeader>
              <h2 className="text-sm font-semibold">{t("settings.behavior")}</h2>
            </CardHeader>
            <CardBody className="space-y-4">
              <SettingRow
                label={t("settings.streamResponses")}
                checked={settings.streamResponses}
                onChange={settings.toggleStreaming}
              />
              <SettingRow
                label={t("settings.showTimestamps")}
                checked={settings.showTimestamps}
                onChange={settings.toggleTimestamps}
              />
            </CardBody>
          </Card>
        </div>
      </main>
    </div>
  );
}

function SettingRow({
  label,
  checked,
  onChange,
}: {
  label: string;
  checked: boolean;
  onChange: () => void;
}) {
  return (
    <div className="flex items-center justify-between">
      <span className="text-sm">{label}</span>
      <button
        onClick={onChange}
        className={`relative h-6 w-11 rounded-full transition-colors ${
          checked ? "bg-primary-600" : "bg-gray-300 dark:bg-gray-600"
        }`}
        role="switch"
        aria-checked={checked}
      >
        <span
          className={`absolute top-0.5 h-5 w-5 rounded-full bg-white shadow transition-transform ${
            checked ? "translate-x-5" : "translate-x-0.5"
          }`}
        />
      </button>
    </div>
  );
}
