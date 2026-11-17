import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { Activity, ChevronRight, Download, Pause, Play } from "lucide-react";
import { cn } from "@/lib/utils";
import { spring } from "@/lib/motion";
import { useActiveDownloads } from "@/hooks/use-queue";
import { pauseDownload, resumeDownload } from "@/lib/api";
import { formatBytes, formatSpeed, formatProgress } from "@/lib/format";
import type { DownloadItem } from "@/lib/api";

function RailItem({ item, index }: { item: DownloadItem; index: number }) {
  const queryClient = useQueryClient();
  const paused = item.status === "paused";

  const toggle = useMutation({
    mutationFn: () => (paused ? resumeDownload(item.id) : pauseDownload(item.id)),
    onSuccess: () => {
      toast.success(
        paused ? `Resumed: ${item.title || item.url}` : `Paused: ${item.title || item.url}`,
      );
      queryClient.invalidateQueries({ queryKey: ["queue"] });
    },
    onError: (error: Error) => toast.error(error.message),
  });

  const pct = formatProgress(item.progress);
  const chipClass = paused ? "chip paused" : item.status === "queued" ? "chip queued" : "chip";
  const chipText = paused ? "Paused" : item.status === "queued" ? "In Queue" : "Running";
  const speed = paused ? "Paused" : item.status === "queued" ? "In Queue" : formatSpeed(item.speed);

  return (
    <motion.div
      animate={{ opacity: 1, y: 0 }}
      className="rail-item"
      initial={{ opacity: 0, y: 8 }}
      key={item.id}
      style={{ animationDelay: `${index * 60}ms` }}
      transition={{ delay: index * 0.06, duration: 0.25, ease: "easeOut" }}
    >
      <div className="rail-item-head">
        <Download strokeWidth={1.75} />
        <span className="rail-item-title" title={item.title || item.url}>
          {item.title || item.url}
        </span>
        <span className={chipClass}>{chipText}</span>
        <button
          aria-label={paused ? "Resume download" : "Pause download"}
          className="btn-icon-tiny"
          disabled={toggle.isPending}
          onClick={() => toggle.mutate()}
          title={paused ? "Resume" : "Pause"}
          type="button"
        >
          {paused ? (
            <Play className="size-3" strokeWidth={2} />
          ) : (
            <Pause className="size-3" strokeWidth={2} />
          )}
        </button>
      </div>
      <p className="rail-item-url" title={item.url}>
        {item.url}
      </p>
      <div className="item-bar">
        <div
          className={cn("item-bar-inner", !paused && item.status === "downloading" && "striped")}
          style={{ width: `${pct}%` }}
        />
      </div>
      <div className="item-meta">
        <span>{formatBytes(item.bytes_downloaded)}</span>
        <span>
          {speed} · {pct}%
        </span>
      </div>
    </motion.div>
  );
}

export function ActiveTasksRail() {
  const [open, setOpen] = useState(false);
  const { items, total } = useActiveDownloads();

  return (
    <motion.aside
      animate={{ width: open ? 320 : 44 }}
      className={cn("rail hidden shrink-0 md:flex", open ? "open" : "closed")}
      id="rail"
      transition={{ type: "spring", stiffness: 260, damping: 30 }}
    >
      <div className="rail-head">
        {open && (
          <motion.div animate={{ opacity: 1 }} className="rail-head-title" initial={{ opacity: 0 }}>
            <Activity strokeWidth={1.75} />
            <p className="label-mono">Active downloads</p>
          </motion.div>
        )}
        <button
          aria-expanded={open}
          aria-label={open ? "Collapse active downloads" : "Expand active downloads"}
          className="rail-toggle"
          onClick={() => setOpen((o) => !o)}
          type="button"
        >
          <ChevronRight
            className={cn("h-4 w-4 transition-transform duration-300", !open && "rotate-180")}
            strokeWidth={1.75}
          />
        </button>
      </div>

      <AnimatePresence mode="wait">
        {open ? (
          <motion.div
            animate={{ opacity: 1 }}
            className="rail-body"
            exit={{ opacity: 0 }}
            initial={{ opacity: 0 }}
            key="open"
          >
            {items.length === 0 && (
              <p className="rail-empty">No active downloads running right now.</p>
            )}
            {items.map((item, i) => (
              <RailItem index={i} item={item} key={item.id} />
            ))}
          </motion.div>
        ) : (
          <motion.div
            animate={{ opacity: 1 }}
            className="rail-closed-body"
            exit={{ opacity: 0 }}
            initial={{ opacity: 0 }}
            key="closed"
            onClick={() => setOpen(true)}
            title="Click to open Active Downloads rail"
          >
            <div className="activity">
              <div className="rail-ripple-ring" />
              <Activity strokeWidth={1.75} />
              {total > 0 && <span className="rail-badge">{total}</span>}
            </div>
            <p className="rail-vertical">Active</p>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.aside>
  );
}
