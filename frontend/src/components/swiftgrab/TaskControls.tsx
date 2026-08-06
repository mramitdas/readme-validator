import { useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { CircleStop, Pause, Play, RotateCcw } from "lucide-react";
import { toast } from "sonner";
import { pauseDownload, resumeDownload, stopDownload, type DownloadItem } from "@/lib/api";
import { cn } from "@/lib/utils";

function useControlAction() {
  const queryClient = useQueryClient();
  const [pending, setPending] = useState(false);

  async function run(action: string, fn: () => Promise<unknown>) {
    if (pending) return;
    setPending(true);
    try {
      await fn();
      await queryClient.invalidateQueries({ queryKey: ["queue"] });
    } catch (err) {
      toast.error(err instanceof Error ? err.message : `Failed to ${action}`);
    } finally {
      setPending(false);
    }
  }

  return { pending, run };
}

const iconBtn =
  "inline-flex h-6 w-6 items-center justify-center rounded-md text-subtle-foreground transition-colors hover:bg-accent hover:text-foreground disabled:pointer-events-none disabled:opacity-40";

export function TaskControls({ item }: { item: DownloadItem }) {
  const { pending, run } = useControlAction();
  const { status } = item;

  const showPause = status === "downloading";
  const showStop = status === "downloading" || status === "paused" || status === "queued";
  const showResume =
    status === "paused" || status === "stopped" || status === "failed" || status === "completed";

  const resumeLabel =
    status === "paused" ? "Resume" : status === "completed" ? "Download again" : "Restart";

  return (
    <div className="flex shrink-0 items-center gap-0.5">
      {showPause && (
        <button
          type="button"
          className={cn(iconBtn)}
          onClick={() => run("pause", () => pauseDownload(item.id))}
          disabled={pending}
          aria-label={`Pause ${item.title || item.url}`}
          title="Pause"
        >
          <Pause className="h-3.5 w-3.5" strokeWidth={1.75} />
        </button>
      )}
      {showResume && (
        <button
          type="button"
          className={cn(iconBtn)}
          onClick={() => run(resumeLabel.toLowerCase(), () => resumeDownload(item.id))}
          disabled={pending}
          aria-label={`${resumeLabel} ${item.title || item.url}`}
          title={resumeLabel}
        >
          {status === "paused" ? (
            <Play className="h-3.5 w-3.5" strokeWidth={1.75} />
          ) : (
            <RotateCcw className="h-3.5 w-3.5" strokeWidth={1.75} />
          )}
        </button>
      )}
      {showStop && (
        <button
          type="button"
          className={cn(iconBtn)}
          onClick={() => run("stop", () => stopDownload(item.id))}
          disabled={pending}
          aria-label={`Stop ${item.title || item.url}`}
          title="Stop"
        >
          <CircleStop className="h-3.5 w-3.5" strokeWidth={1.75} />
        </button>
      )}
    </div>
  );
}
