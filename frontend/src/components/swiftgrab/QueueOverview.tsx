import { Link } from "@tanstack/react-router";
import { ChevronRight, Inbox } from "lucide-react";
import type { QueueResponse } from "@/lib/api";
import { cn } from "@/lib/utils";

const ITEMS = [
  { key: "active", label: "Downloading", tone: "text-primary", bar: "bg-primary" },
  { key: "queued", label: "Queued", tone: "text-warning", bar: "bg-warning" },
  { key: "completed", label: "Completed", tone: "text-success", bar: "bg-success" },
  { key: "failed", label: "Failed", tone: "text-destructive", bar: "bg-destructive" },
] as const;

type QueueItemKey = (typeof ITEMS)[number]["key"];

export function QueueOverview({ queue }: { queue: QueueResponse | undefined }) {
  const active = queue?.active?.length ?? 0;
  const queued = queue?.queued?.length ?? 0;
  const completed = queue?.completed?.length ?? 0;
  const failed = queue?.failed?.length ?? 0;
  const values: Record<QueueItemKey, number> = { active, queued, completed, failed };
  const total = active + queued + completed + failed;

  return (
    <section className="panel p-5">
      <div className="flex items-center justify-between gap-3">
        <p className="label-mono">Queue overview</p>
        {total > 0 && (
          <Link
            to="/tasks"
            className="inline-flex items-center gap-1 text-xs font-medium text-primary hover:underline"
          >
            View tasks
            <ChevronRight className="h-3.5 w-3.5" strokeWidth={2} />
          </Link>
        )}
      </div>

      {total === 0 ? (
        <div className="mt-6 flex flex-col items-center gap-2 rounded-xl border border-dashed border-border py-10 text-center">
          <Inbox className="size-6 text-muted-foreground" />
          <p className="text-sm text-muted-foreground">
            No downloads yet. Add a URL to get started.
          </p>
        </div>
      ) : (
        <>
          <div className="mt-4 grid grid-cols-2 gap-x-6 gap-y-4 sm:grid-cols-4">
            {ITEMS.map((item) => (
              <div key={item.key}>
                <p className="font-mono text-2xl font-bold tracking-tight">{values[item.key]}</p>
                <p className={cn("label-mono mt-1", item.tone)}>{item.label}</p>
              </div>
            ))}
          </div>
          <div className="mt-5 flex h-1.5 w-full overflow-hidden rounded-full bg-muted">
            {ITEMS.filter((item) => values[item.key] > 0).map((item) => (
              <div
                key={item.key}
                className={cn("h-full", item.bar)}
                style={{ width: `${(values[item.key] / total) * 100}%` }}
              />
            ))}
          </div>
        </>
      )}
    </section>
  );
}
