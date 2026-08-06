import type { DownloadStatus } from "@/lib/api";

export const downloadStatusMeta: Record<DownloadStatus, { label: string; className: string }> = {
  downloading: { label: "Downloading", className: "text-primary" },
  queued: { label: "Queued", className: "text-warning" },
  completed: { label: "Completed", className: "text-success" },
  failed: { label: "Failed", className: "text-destructive" },
  paused: { label: "Paused", className: "text-info" },
  stopped: { label: "Stopped", className: "text-subtle-foreground" },
};

export const statusBarTone: Record<DownloadStatus, string> = {
  downloading: "bg-primary",
  queued: "bg-warning",
  completed: "bg-success",
  failed: "bg-destructive",
  paused: "bg-info",
  stopped: "bg-muted-foreground",
};

export function humanizeStatus(status: DownloadStatus): string {
  return downloadStatusMeta[status]?.label ?? status;
}
