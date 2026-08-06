import { Link, createFileRoute } from "@tanstack/react-router";
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Clock,
  Download,
  ListChecks,
  Radar,
} from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { StatCard } from "@/components/swiftgrab/StatCard";
import { useQueue } from "@/hooks/use-queue";
import { ConnectionBanner } from "@/components/swiftgrab/ConnectionBanner";
import { getApiBaseUrl } from "@/lib/api";

export const Route = createFileRoute("/")({ component: Index });

const quickActions = [
  {
    to: "/downloads" as const,
    icon: Download,
    title: "Add downloads",
    description: "Queue single or bulk videos.",
  },
  {
    to: "/crawler" as const,
    icon: Radar,
    title: "Crawl a site",
    description: "Discover URLs from a search page.",
  },
  {
    to: "/tasks" as const,
    icon: ListChecks,
    title: "View tasks",
    description: "Monitor live download progress.",
  },
];

function Index() {
  const queue = useQueue();
  const data = queue.data;
  const active = data?.active ?? [];
  const queued = data?.queued ?? [];
  const completed = data?.completed ?? [];
  const failed = data?.failed ?? [];

  return (
    <AppShell title="Dashboard" subtitle="Live download overview">
      {queue.isError ? (
        <div className="mb-4">
          <ConnectionBanner baseUrl={getApiBaseUrl()} />
        </div>
      ) : null}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label="Active" value={active.length} icon={Activity} tint="text-info" />
        <StatCard label="Queued" value={queued.length} icon={Clock} tint="text-warning" />
        <StatCard
          label="Completed"
          value={completed.length}
          icon={CheckCircle2}
          tint="text-success"
        />
        <StatCard
          label="Failed"
          value={failed.length}
          icon={AlertTriangle}
          tint="text-destructive"
        />
      </div>

      <div className="mt-6 grid gap-4 md:grid-cols-3">
        {quickActions.map((action) => {
          const IconC = action.icon;
          return (
            <Link
              key={action.to}
              to={action.to}
              className="panel group block p-5 transition-all hover:border-border-strong"
            >
              <div className="grid h-10 w-10 place-items-center rounded-lg bg-primary-soft text-primary">
                <IconC className="h-5 w-5" strokeWidth={1.75} />
              </div>
              <h2 className="mt-4 text-base font-semibold">{action.title}</h2>
              <p className="mt-1 text-sm text-muted-foreground">{action.description}</p>
            </Link>
          );
        })}
      </div>

      <div className="mt-6 panel p-5">
        <p className="label-mono">Latest activity</p>
        <ul className="mt-4 space-y-3">
          {[...active, ...queued, ...completed, ...failed].slice(0, 6).map((item) => (
            <li key={item.id} className="flex items-center gap-3 text-sm">
              <span className="h-1.5 w-1.5 shrink-0 rounded-full bg-primary" />
              <span className="min-w-0 truncate">{item.title || item.url}</span>
              <span className="ml-auto shrink-0 font-mono text-[11px] text-subtle-foreground capitalize">
                {item.status}
              </span>
            </li>
          ))}
          {active.length + queued.length + completed.length + failed.length === 0 && (
            <li className="text-sm text-muted-foreground">
              No downloads yet. Add a URL from the Downloads page.
            </li>
          )}
        </ul>
      </div>
    </AppShell>
  );
}
