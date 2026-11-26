import { useState } from "react";
import { createFileRoute } from "@tanstack/react-router";
import { ArrowUpDown, Search } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { ConnectionBanner } from "@/components/swiftgrab/ConnectionBanner";
import { TaskControls } from "@/components/swiftgrab/TaskControls";
import { useQueue } from "@/hooks/use-queue";
import { getApiBaseUrl, type DownloadItem, type DownloadStatus } from "@/lib/api";
import { formatBytes, formatEta, formatProgress, formatSpeed } from "@/lib/format";
import { downloadStatusMeta, humanizeStatus, statusBarTone } from "@/lib/status";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/tasks")({ component: TasksPage });

type StatusFilter = DownloadStatus | "all";
type SortMode = "status" | "progress";

const STATUS_FILTERS: { value: StatusFilter; label: string }[] = [
  { value: "all", label: "All" },
  { value: "downloading", label: "Downloading" },
  { value: "queued", label: "Queued" },
  { value: "paused", label: "Paused" },
  { value: "stopped", label: "Stopped" },
  { value: "completed", label: "Completed" },
  { value: "failed", label: "Failed" },
];

const STATUS_ORDER: Record<DownloadStatus, number> = {
  downloading: 0,
  paused: 1,
  queued: 2,
  completed: 3,
  stopped: 4,
  failed: 5,
};

function TasksPage() {
  const queue = useQueue();
  const [query, setQuery] = useState("");
  const [status, setStatus] = useState<StatusFilter>("all");
  const [sort, setSort] = useState<SortMode>("status");

  const all = [
    ...(queue.data?.active ?? []),
    ...(queue.data?.queued ?? []),
    ...(queue.data?.completed ?? []),
    ...(queue.data?.failed ?? []),
    ...(queue.data?.stopped ?? []),
  ];

  const countByStatus: Record<StatusFilter, number> = {
    all: all.length,
    downloading: 0,
    queued: 0,
    completed: 0,
    failed: 0,
    paused: 0,
    stopped: 0,
  };
  all.forEach((item) => {
    countByStatus[item.status] = (countByStatus[item.status] ?? 0) + 1;
  });

  const q = query.trim().toLowerCase();
  const filtered = all.filter((item) => {
    const matchesQuery = !q || (item.title || item.url).toLowerCase().includes(q);
    const matchesStatus = status === "all" || item.status === status;
    return matchesQuery && matchesStatus;
  });

  const sortKey = (item: DownloadItem) =>
    item.status === "completed" ? 100 : (item.progress ?? 0);
  const sorted = [...filtered].sort((a, b) =>
    sort === "progress" ? sortKey(b) - sortKey(a) : STATUS_ORDER[a.status] - STATUS_ORDER[b.status],
  );

  return (
    <AppShell
      title="Tasks"
      subtitle={`${filtered.length} item${filtered.length === 1 ? "" : "s"} in the queue`}
    >
      {queue.isError ? (
        <div className="mb-4">
          <ConnectionBanner baseUrl={getApiBaseUrl()} />
        </div>
      ) : null}

      <div className="flex flex-wrap items-center gap-2">
        <div className="relative min-w-0 flex-1">
          <Search
            aria-hidden="true"
            className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground"
            strokeWidth={1.75}
          />
          <input
            type="search"
            name="task-search"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Search title or URL"
            aria-label="Search tasks"
            className="h-9 w-full rounded-lg border border-input bg-card pl-9 pr-3 text-sm placeholder:text-muted-foreground focus:border-primary focus:outline-none focus:ring-1 focus:ring-primary"
          />
        </div>

        <div className="flex items-center gap-1 rounded-lg border border-input bg-card p-1">
          {(["status", "progress"] as const).map((mode) => (
            <button
              key={mode}
              type="button"
              onClick={() => setSort(mode)}
              aria-pressed={sort === mode}
              className={cn(
                "inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium capitalize transition-colors",
                sort === mode
                  ? "bg-primary/15 text-primary"
                  : "text-muted-foreground hover:text-foreground",
              )}
            >
              <ArrowUpDown className="h-3 w-3" strokeWidth={1.75} />
              {mode}
            </button>
          ))}
        </div>
      </div>

      <div className="mt-3 flex flex-wrap gap-1 rounded-xl border border-border bg-card p-1">
        {STATUS_FILTERS.map(({ value, label }) => (
          <button
            key={value}
            type="button"
            onClick={() => setStatus(value)}
            aria-pressed={status === value}
            className={cn(
              "flex-1 rounded-lg px-3 py-1.5 text-xs font-medium transition-colors",
              status === value
                ? "bg-primary/15 text-primary"
                : "text-muted-foreground hover:text-foreground",
            )}
          >
            {label} ({countByStatus[value]})
          </button>
        ))}
      </div>

      <div className="mt-4 flex items-center justify-between">
        <p className="label-mono">
          {all.length} total
          <span className="mx-1.5">·</span>
          <span className="text-primary">{queue.data?.active.length ?? 0} downloading</span>
          <span className="mx-1.5">·</span>
          {queue.data?.queued.length ?? 0} queued
          <span className="mx-1.5">·</span>
          <span className="text-success">{queue.data?.completed.length ?? 0} completed</span>
          <span className="mx-1.5">·</span>
          <span className="text-destructive">{queue.data?.failed.length ?? 0} failed</span>
        </p>
      </div>

      <div className="mt-3 panel overflow-hidden">
        {sorted.length === 0 ? (
          <p className="px-4 py-10 text-center text-sm text-muted-foreground">
            No tasks match your filters.
          </p>
        ) : (
          <ul className="divide-y divide-border">
            {sorted.map((item) => (
              <TaskRow key={item.id} item={item} />
            ))}
          </ul>
        )}
      </div>
    </AppShell>
  );
}

function TaskRow({ item }: { item: DownloadItem }) {
  const meta = downloadStatusMeta[item.status];
  const fileTitle = item.file_path
    ? (item.file_path.split(/[\\/]/).pop() ?? "").replace(/\.[^.]+$/, "")
    : "";
  const title = item.title || fileTitle;
  const showProgress =
    item.status === "downloading" || item.status === "queued" || item.status === "paused";
  const progress = item.status === "completed" ? 100 : formatProgress(item.progress);
  const showSpeed = item.status === "downloading" && (item.speed ?? 0) > 0;
  const measuring = item.status === "downloading" && item.phase === "measuring";

  return (
    <li className="px-4 py-3">
      <div className="flex items-center gap-2.5">
        <span className={cn("h-1.5 w-1.5 shrink-0 rounded-full", meta.className)} />
        <span className="min-w-0 flex-1 truncate text-sm font-medium">{title || item.url}</span>
        <span className={cn("shrink-0 font-mono text-[11px]", meta.className)}>
          {humanizeStatus(item.status)}
        </span>
        <TaskControls item={item} />
      </div>
      <div className="mt-0.5 flex items-center gap-2 pl-4">
        {title ? (
          <p className="min-w-0 flex-1 truncate text-xs text-muted-foreground">{item.url}</p>
        ) : null}
        {showProgress && !measuring && (
          <span className="shrink-0 font-mono text-[10px] text-subtle-foreground">{progress}%</span>
        )}
        {measuring && (
          <span className="shrink-0 font-mono text-[10px] text-info">measuring size…</span>
        )}
      </div>
      {showProgress && (
        <div className="ml-4 mt-1.5 h-1 overflow-hidden rounded-full bg-muted">
          <div
            className={cn(
              "h-full rounded-full transition-[width] duration-500",
              statusBarTone[item.status],
            )}
            style={{ width: `${progress}%` }}
          />
        </div>
      )}
      {(showSpeed || item.total_bytes || item.eta) && !measuring && (
        <div className="ml-4 mt-1.5 flex items-center gap-3 pl-0 font-mono text-[10px] text-subtle-foreground">
          {item.total_bytes ? <span>{formatBytes(item.total_bytes)}</span> : null}
          {showSpeed ? <span>{formatSpeed(item.speed)}</span> : null}
          {item.eta ? <span>ETA {formatEta(item.eta)}</span> : null}
        </div>
      )}
    </li>
  );
}
