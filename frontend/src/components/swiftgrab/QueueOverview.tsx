import { Link } from "@tanstack/react-router";
import { ChevronRight, Inbox } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import type { QueueResponse } from "@/lib/api";
import { cn } from "@/lib/utils";

const ITEMS = [
  { key: "active", label: "Downloading", tone: "tone-primary", hint: "Actively streaming down" },
  { key: "queued", label: "Queued", tone: "tone-warning", hint: "Waiting for worker slots" },
  { key: "completed", label: "Completed", tone: "tone-success", hint: "Finished and stored" },
  { key: "failed", label: "Failed", tone: "tone-destructive", hint: "Requires inspection" },
] as const;

type QueueItemKey = (typeof ITEMS)[number]["key"];

function animateValue(elem: HTMLElement, start: number, end: number, duration = 800) {
  if (start === end) {
    elem.textContent = String(end);
    return;
  }
  const range = end - start;
  let startTime: number | null = null;
  const step = (timestamp: number) => {
    if (startTime === null) startTime = timestamp;
    const progress = Math.min((timestamp - startTime) / duration, 1);
    const ease = progress === 1 ? 1 : 1 - Math.pow(2, -10 * progress);
    elem.textContent = String(Math.floor(ease * range + start));
    if (progress < 1) requestAnimationFrame(step);
    else elem.textContent = String(end);
  };
  requestAnimationFrame(step);
}

export function QueueOverview({ queue }: { queue: QueueResponse | undefined }) {
  const active = queue?.active?.length ?? 0;
  const queued = queue?.queued?.length ?? 0;
  const completed = queue?.completed?.length ?? 0;
  const failed = queue?.failed?.length ?? 0;
  const values: Record<QueueItemKey, number> = { active, queued, completed, failed };
  const total = active + queued + completed + failed;

  const prev = useRef({ active: 0, queued: 0, completed: 0, failed: 0 });
  const first = useRef(true);
  const [pop, setPop] = useState<QueueItemKey | null>(null);

  useEffect(() => {
    const statEls: Record<QueueItemKey, HTMLElement | null> = {
      active: document.getElementById("stat-active"),
      queued: document.getElementById("stat-queued"),
      completed: document.getElementById("stat-completed"),
      failed: document.getElementById("stat-failed"),
    };
    if (first.current) {
      (["active", "queued", "completed", "failed"] as const).forEach((key, i) => {
        if (statEls[key]) animateValue(statEls[key]!, 0, values[key], 700 + i * 200);
      });
      first.current = false;
    } else {
      (["active", "queued", "completed", "failed"] as const).forEach((key) => {
        if (prev.current[key] !== values[key]) {
          const el = statEls[key];
          if (el) el.textContent = String(values[key]);
          setPop(key);
        }
      });
    }
    prev.current = { active, queued, completed, failed };
  });

  useEffect(() => {
    if (!pop) return;
    const id = setTimeout(() => setPop(null), 350);
    return () => clearTimeout(id);
  }, [pop]);

  return (
    <section className="panel">
      <div className="panel-head">
        <p className="label-mono">Queue overview</p>
        {total > 0 && (
          <Link to="/tasks" className="view-tasks">
            View tasks
            <ChevronRight strokeWidth={2} />
          </Link>
        )}
      </div>

      {total === 0 ? (
        <div className="empty">
          <Inbox />
          <p>No downloads yet. Add a URL to get started.</p>
        </div>
      ) : (
        <>
          <div className="stats">
            {ITEMS.map((item) => (
              <div className={cn("stat-card-item", item.tone)} key={item.key} title={item.hint}>
                <span
                  className={cn("stat-value", pop === item.key && "pop")}
                  id={`stat-${item.key}`}
                >
                  {values[item.key]}
                </span>
                <p className={cn("label-mono stat-label", item.tone)}>{item.label}</p>
              </div>
            ))}
          </div>
          <div className="queue-bar" title="Queue distribution">
            {ITEMS.filter((item) => values[item.key] > 0).map((item) => (
              <div
                className={
                  item.key === "active"
                    ? "seg-active"
                    : item.key === "queued"
                      ? "seg-queued"
                      : item.key === "completed"
                        ? "seg-completed"
                        : "seg-failed"
                }
                key={item.key}
                style={{ width: `${(values[item.key] / total) * 100}%` }}
                title={item.label}
              />
            ))}
          </div>
        </>
      )}
    </section>
  );
}
