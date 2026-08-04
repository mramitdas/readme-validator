import { useState } from "react";
import { Inbox } from "lucide-react";
import type { DownloadItem, QueueResponse } from "@/lib/api";
import { DownloadRow } from "./DownloadRow";

const FILTERS = ["all", "active", "queued", "completed", "failed"] as const;
type Filter = (typeof FILTERS)[number];

export function DownloadList({ queue }: { queue: QueueResponse | undefined }) {
  const [filter, setFilter] = useState<Filter>("all");

  const active = queue?.active ?? [];
  const queued = queue?.queued ?? [];
  const completed = queue?.completed ?? [];
  const failed = queue?.failed ?? [];

  const byFilter: Record<Filter, DownloadItem[]> = {
    all: [...active, ...queued, ...completed, ...failed],
    active,
    queued,
    completed,
    failed,
  };
  const items = byFilter[filter];

  return (
    <section className="space-y-4">
      <div className="flex flex-wrap gap-1 rounded-xl border border-border bg-card p-1">
        {FILTERS.map((value) => (
          <button
            key={value}
            type="button"
            onClick={() => setFilter(value)}
            className={`flex-1 rounded-lg px-3 py-1.5 text-xs font-medium capitalize transition-colors ${
              filter === value
                ? "bg-primary/15 text-primary"
                : "text-muted-foreground hover:text-foreground"
            }`}
          >
            {value} ({byFilter[value].length})
          </button>
        ))}
      </div>

      {items.length === 0 ? (
        <div className="flex flex-col items-center gap-2 rounded-xl border border-dashed border-border py-14 text-center">
          <Inbox className="size-6 text-muted-foreground" />
          <p className="text-sm text-muted-foreground">
            {filter === "all"
              ? "No downloads yet. Add a URL to get started."
              : `No ${filter} downloads.`}
          </p>
        </div>
      ) : (
        <ul className="space-y-3">
          {items.map((item) => (
            <DownloadRow key={item.id} item={item} />
          ))}
        </ul>
      )}
    </section>
  );
}
