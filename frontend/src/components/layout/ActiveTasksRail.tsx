import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Activity, ChevronRight, Download } from "lucide-react";
import { cn } from "@/lib/utils";
import { spring } from "@/lib/motion";
import { useActiveDownloads } from "@/hooks/use-queue";
import { formatBytes, formatSpeed, formatProgress } from "@/lib/format";

export function ActiveTasksRail() {
  const [open, setOpen] = useState(false);
  const { items, total } = useActiveDownloads();

  return (
    <motion.aside
      animate={{ width: open ? 300 : 44 }}
      transition={spring}
      className="hidden shrink-0 flex-col border-l border-border bg-sidebar md:flex"
    >
      <div
        className={cn(
          "flex items-center border-b border-border",
          open ? "justify-between px-4 py-3" : "justify-center",
        )}
      >
        {open && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="flex items-center gap-2"
          >
            <Activity className="h-4 w-4 text-primary" strokeWidth={1.75} />
            <p className="label-mono">Active downloads</p>
          </motion.div>
        )}
        <button
          type="button"
          onClick={() => setOpen((o) => !o)}
          aria-expanded={open}
          aria-label={open ? "Collapse active downloads" : "Expand active downloads"}
          className={cn(
            "grid place-items-center text-muted-foreground hover:bg-muted active:scale-95",
            open ? "h-7 w-7 rounded-md" : "h-11 w-11",
          )}
        >
          <ChevronRight
            className={cn(
              "h-4 w-4 transition-transform duration-300",
              open ? "rotate-0" : "rotate-180",
            )}
            strokeWidth={1.75}
          />
        </button>
      </div>

      <AnimatePresence mode="wait">
        {open ? (
          <motion.div
            key="e"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="min-h-0 flex-1 space-y-3 overflow-y-auto p-3"
          >
            {items.length === 0 && (
              <p className="p-3 text-xs text-subtle-foreground">Nothing running right now.</p>
            )}
            {items.map((item, i) => {
              const pct = formatProgress(item.progress);
              return (
                <motion.div
                  key={item.id}
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: i * 0.06, duration: 0.25, ease: "easeOut" }}
                >
                  <div className="block rounded-lg border border-border bg-card p-3 transition-colors hover:border-border-strong">
                    <div className="flex items-center gap-2">
                      <Download className="h-3.5 w-3.5 text-primary" strokeWidth={1.75} />
                      <span className="min-w-0 flex-1 truncate font-mono text-xs">
                        {item.title || item.url}
                      </span>
                      <span className="rounded-full bg-primary-soft px-2 py-0.5 text-[10px] font-medium text-primary">
                        {item.status === "downloading"
                          ? "Running"
                          : item.status === "paused"
                            ? "Paused"
                            : "Queued"}
                      </span>
                    </div>
                    <p className="mt-1.5 truncate text-[11px] text-subtle-foreground">{item.url}</p>
                    <div className="mt-2 h-1 overflow-hidden rounded-full bg-muted">
                      <div
                        className="h-full rounded-full bg-primary transition-[width] duration-500"
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                    <p className="mt-1.5 flex justify-between font-mono text-[10px] text-subtle-foreground">
                      <span>{formatBytes(item.bytes_downloaded)}</span>
                      <span>
                        {formatSpeed(item.speed)} · {pct}%
                      </span>
                    </p>
                  </div>
                </motion.div>
              );
            })}
          </motion.div>
        ) : (
          <motion.div
            key="c"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="flex flex-1 flex-col items-center gap-3 pt-4"
          >
            <div className="relative">
              <Activity className="h-4 w-4 text-primary" strokeWidth={1.75} />
              {total > 0 && (
                <span className="absolute -right-1.5 -top-1.5 grid h-4 min-w-4 place-items-center rounded-full bg-primary px-1 font-mono text-[9px] font-bold text-primary-foreground animate-pulse">
                  {total}
                </span>
              )}
            </div>
            <p
              className="label-mono"
              style={{ writingMode: "vertical-rl", transform: "rotate(180deg)" }}
            >
              Active
            </p>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.aside>
  );
}
