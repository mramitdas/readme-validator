const DEFAULT_API_BASE_URL = (
  (import.meta.env["VITE_API_BASE_URL"] as string | undefined) ?? "http://localhost:8000"
).replace(/\/$/, "");

const API_BASE_KEY = "swiftgrab-api-base";

export function getApiBaseUrl(): string {
  if (typeof window !== "undefined") {
    const override = window.localStorage.getItem(API_BASE_KEY);
    if (override) return override.replace(/\/$/, "");
  }
  return DEFAULT_API_BASE_URL;
}

export function setApiBaseUrl(url: string): void {
  const normalized = url.trim().replace(/\/$/, "");
  if (normalized) {
    window.localStorage.setItem(API_BASE_KEY, normalized);
  } else {
    window.localStorage.removeItem(API_BASE_KEY);
  }
}

export function resetApiBaseUrl(): void {
  window.localStorage.removeItem(API_BASE_KEY);
}

export const API_BASE_URL = DEFAULT_API_BASE_URL;

export type DownloadStatus =
  "queued" | "downloading" | "completed" | "failed" | "paused" | "stopped";

export interface DownloadItem {
  id: string;
  url: string;
  title?: string | null;
  status: DownloadStatus;
  progress?: number | null;
  bytes_downloaded?: number | null;
  total_bytes?: number | null;
  speed?: number | null;
  eta?: string | null;
  phase?: string | null;
  file_path?: string | null;
  error?: string | null;
}

export interface QueueResponse {
  queued: DownloadItem[];
  active: DownloadItem[];
  completed: DownloadItem[];
  failed: DownloadItem[];
  stopped: DownloadItem[];
  active_limit?: number;
}

export interface ConfigItem {
  key: string;
  value: string;
  type: "str" | "int";
  requires_restart: boolean;
  label: string;
}

export interface ConfigResponse {
  settings: ConfigItem[];
}

export interface CrawlerJob {
  job_id?: string;
  status?: string;
  message?: string;
  url?: string;
  urls_found?: number;
  pages_crawled?: number;
  error?: string | null;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const baseUrl = getApiBaseUrl();
  let response: Response;
  try {
    response = await fetch(`${baseUrl}${path}`, {
      ...init,
      headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    });
  } catch {
    throw new Error(`Can't reach the SwiftGrab backend at ${baseUrl}`);
  }

  const text = await response.text();
  let payload: unknown = null;
  try {
    payload = text ? JSON.parse(text) : null;
  } catch {
    payload = null;
  }

  if (!response.ok) {
    const detail =
      payload && typeof payload === "object" && "detail" in payload
        ? String((payload as { detail: unknown }).detail)
        : `Request failed (${response.status})`;
    throw new Error(detail);
  }

  return payload as T;
}

export function fetchQueue() {
  return request<QueueResponse>("/api/v1/downloader/queue");
}

export function addDownload(url: string) {
  return request<{ message?: string; download?: DownloadItem }>("/api/v1/downloader/add", {
    method: "POST",
    body: JSON.stringify({ url }),
  });
}

export function addBulkDownloads(urls: string[]) {
  return request<{ message?: string; added_count?: number; downloads?: DownloadItem[] }>(
    "/api/v1/downloader/add-bulk",
    { method: "POST", body: JSON.stringify({ urls }) },
  );
}

export function pauseDownload(id: string) {
  return request<DownloadItem>(`/api/v1/downloader/${id}/pause`, { method: "POST" });
}

export function resumeDownload(id: string) {
  return request<DownloadItem>(`/api/v1/downloader/${id}/resume`, { method: "POST" });
}

export function stopDownload(id: string) {
  return request<DownloadItem>(`/api/v1/downloader/${id}/stop`, { method: "POST" });
}

export function startCrawl(input: { url: string; max_pages?: number; max_urls?: number }) {
  return request<CrawlerJob>("/api/v1/crawler/milfnut/url", {
    method: "POST",
    body: JSON.stringify(input),
  });
}

export function fetchCrawlerJob(jobId: string) {
  return request<CrawlerJob>(`/api/v1/crawler/${jobId}`);
}

export function fetchConfig() {
  return request<ConfigResponse>("/api/v1/config");
}

export function updateConfig(settings: Record<string, string>) {
  return request<ConfigResponse>("/api/v1/config", {
    method: "PUT",
    body: JSON.stringify({ settings }),
  });
}

export function resetConfigSetting(key: string) {
  return request<ConfigResponse>(`/api/v1/config/${key}`, {
    method: "DELETE",
  });
}

export function isValidHttpUrl(value: string) {
  try {
    const parsed = new URL(value.trim());
    return parsed.protocol === "http:" || parsed.protocol === "https:";
  } catch {
    return false;
  }
}
