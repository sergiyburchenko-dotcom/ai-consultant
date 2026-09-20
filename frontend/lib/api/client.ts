// Base API client (browser-side)

import type { ApiError } from "@/lib/types/api";

const DEFAULT_TIMEOUT = 30000;

interface RequestOptions extends RequestInit {
  timeout?: number;
  baseUrl?: string;
  params?: Record<string, string | number | boolean | undefined>;
}

export class ApiClient {
  private baseUrl: string;
  private defaultHeaders: Record<string, string>;
  private token: string | null = null;

  constructor(baseUrl: string = "") {
    this.baseUrl = baseUrl;
    this.defaultHeaders = {
      "Content-Type": "application/json",
      Accept: "application/json",
    };
  }

  setToken(token: string | null) {
    this.token = token;
  }

  getBaseUrl(): string {
    return this.baseUrl;
  }

  buildUrl(path: string, params?: Record<string, string | number | boolean | undefined>): string {
    const rawBase = this.baseUrl || "";
    let url: URL;

    if (rawBase.startsWith("http")) {
      url = new URL(path.startsWith("/") ? path : `/${path}`, rawBase);
    } else {
      const origin = typeof window !== "undefined" ? window.location.origin : "http://localhost";
      const prefix = rawBase.endsWith("/") ? rawBase.slice(0, -1) : rawBase;
      const suffix = path.startsWith("/") ? path : `/${path}`;
      url = new URL(prefix + suffix, origin);
    }

    if (params) {
      Object.entries(params).forEach(([k, v]) => {
        if (v !== undefined && v !== null) url.searchParams.set(k, String(v));
      });
    }
    return url.toString();
  }

  async request<T = unknown>(path: string, options: RequestOptions = {}, isUpload = false): Promise<T> {
    const { timeout = DEFAULT_TIMEOUT, params, baseUrl: _, ...fetchOptions } = options;

    const url = this.buildUrl(path, params);
    const headers: Record<string, string> = isUpload
      ? { Accept: "application/json", ...(fetchOptions.headers as Record<string, string> | undefined) }
      : { ...this.defaultHeaders, ...(fetchOptions.headers as Record<string, string> | undefined) };
    if (this.token) headers["Authorization"] = `Bearer ${this.token}`;

    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeout);

    try {
      const response = await fetch(url, {
        ...fetchOptions,
        headers,
        signal: controller.signal,
      });

      clearTimeout(timer);

      if (!response.ok) {
        const error: ApiError = {
          message: response.statusText || "Request failed",
          status: response.status,
        };
        try {
          const data = await response.json();
          error.message = data.message || data.error || error.message;
          error.details = data;
        } catch {
          /* ignore */
        }
        throw error;
      }

      const contentType = response.headers.get("content-type") || "";
      if (contentType.includes("application/json")) {
        return (await response.json()) as T;
      }
      if (contentType.startsWith("audio/") || contentType.startsWith("video/")) {
        return (await response.blob()) as unknown as T;
      }
      return (await response.text()) as unknown as T;
    } catch (err) {
      clearTimeout(timer);
      if ((err as ApiError).status) throw err;
      if ((err as Error).name === "AbortError") {
        const e: ApiError = { message: "Request timeout", code: "TIMEOUT" };
        throw e;
      }
      throw { message: (err as Error).message, code: "NETWORK_ERROR" } as ApiError;
    }
  }

  get<T = unknown>(path: string, params?: Record<string, string | number | boolean | undefined>) {
    return this.request<T>(path, { method: "GET", params });
  }
  post<T = unknown>(path: string, body?: unknown, options?: RequestOptions) {
    return this.request<T>(path, {
      method: "POST",
      body: body ? JSON.stringify(body) : undefined,
      ...options,
    });
  }
  put<T = unknown>(path: string, body?: unknown) {
    return this.request<T>(path, { method: "PUT", body: body ? JSON.stringify(body) : undefined });
  }
  delete<T = unknown>(path: string) {
    return this.request<T>(path, { method: "DELETE" });
  }
  upload<T = unknown>(path: string, formData: FormData) {
    return this.request<T>(path, { method: "POST", body: formData, headers: {} as Record<string, string> }, true);
  }
}

// Singleton instances
export const backendClient = new ApiClient(
  process.env.NEXT_PUBLIC_BACKEND_URL || "",
);
export const avatarClient = new ApiClient(
  process.env.NEXT_PUBLIC_AVATAR_SERVICE_URL || "/avatar",
);
export const sttClient = new ApiClient(
  process.env.NEXT_PUBLIC_STT_SERVICE_URL || "/stt",
);
export const ttsClient = new ApiClient(
  process.env.NEXT_PUBLIC_TTS_SERVICE_URL || "/tts",
);
export const llmClient = new ApiClient(
  process.env.NEXT_PUBLIC_LLM_SERVICE_URL || "",
);
