import type { DownloadItem } from "@/lib/api";
import { formatBytes, formatProgress, formatSpeed } from "@/lib/format";

const QUEUED_BADGE = "border-border bg-surface text-muted-foreground";
const QUEUED_BAR = "bg-muted-foreground/50";

const badgeTone: Record<string, string> = {
  queued: QUEUED_BADGE,
  downloading: "border-primary/40 bg-primary/15 text-primary",
  completed: "border-success/40 bg-success/15 text-success",
  failed: "border-destructive/40 bg-destructive/15 text-destructive",
};

const barTone: Record<string, string> = {
  queued: QUEUED_BAR,
  downloading: "bg-primary",
  completed: "bg-success",
  failed: "bg-destructive",
};

export function DownloadRow({ item }: { item: DownloadItem }) {
  const status = item.status ?? "queued";
  const progress = status === "completed" ? 100 : formatProgress(item.progress);

  return (
    <li className="rounded-xl border border-border bg-card p-4">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="truncate text-sm font-medium">{item.title || item.url}</p>
          <p className="mt-0.5 truncate text-xs text-muted-foreground">{item.url}</p>
        </div>
        <span
          className={`shrink-0 rounded-full border px-2 py-0.5 text-[11px] font-medium capitalize ${
            badgeTone[status] ?? QUEUED_BADGE
          }`}
        >
          {status}
        </span>
      </div>

      <div className="mt-3 h-1.5 w-full overflow-hidden rounded-full bg-surface">
        <div
          className={`h-full rounded-full transition-all duration-500 ease-out ${
            barTone[status] ?? QUEUED_BAR
          }`}
          style={{ width: `${progress}%` }}
        />
      </div>

      <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-muted-foreground">
        <span className="font-medium text-foreground">{progress}%</span>
        <span>{formatBytes(item.bytes_downloaded)}</span>
        <span>{formatSpeed(item.speed)}</span>
        {item.phase && item.phase !== status ? (
          <span className="capitalize">{item.phase}</span>
        ) : null}
      </div>

      {item.error ? <p className="mt-2 text-xs text-destructive">{item.error}</p> : null}
    </li>
  );
}
