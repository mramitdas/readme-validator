export const API_BASE_URL = (
  (import.meta.env["VITE_API_BASE_URL"] as string | undefined) ?? "http://localhost:8000"
).replace(/\/$/, "");

export type DownloadStatus = "queued" | "downloading" | "completed" | "failed";

export interface DownloadItem {
  id: string;
  url: string;
  title?: string | null;
  status: DownloadStatus;
  progress?: number | null;
  bytes_downloaded?: number | null;
  speed?: number | null;
  phase?: string | null;
  file_path?: string | null;
  error?: string | null;
}

export interface QueueResponse {
  queued: DownloadItem[];
  active: DownloadItem[];
  completed: DownloadItem[];
  failed: DownloadItem[];
  active_limit?: number;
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
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    });
  } catch {
    throw new Error(`Can't reach the SwiftGrab backend at ${API_BASE_URL}`);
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

export function startCrawl(input: { url: string; max_pages?: number; max_urls?: number }) {
  return request<CrawlerJob>("/api/v1/crawler/milfnut/url", {
    method: "POST",
    body: JSON.stringify(input),
  });
}

export function fetchCrawlerJob(jobId: string) {
  return request<CrawlerJob>(`/api/v1/crawler/${jobId}`);
}

export function isValidHttpUrl(value: string) {
  try {
    const parsed = new URL(value.trim());
    return parsed.protocol === "http:" || parsed.protocol === "https:";
  } catch {
    return false;
  }
}
