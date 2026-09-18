"use client";

import { useEffect } from "react";

/** Register the service worker once (production only). */
export function SwRegister() {
  useEffect(() => {
    if (process.env.NODE_ENV !== "production") return;
    if (!("serviceWorker" in navigator)) return;
    navigator.serviceWorker.register("/sw.js").catch(() => {
      // Offline support is best-effort; app works without it.
    });
  }, []);
  return null;
}
