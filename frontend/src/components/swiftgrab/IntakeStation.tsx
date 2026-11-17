import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { toast } from "sonner";
import { Check, ClipboardList, Plus, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { cn } from "@/lib/utils";

const DEMO_BATCH = [
  "https://youtube.com/watch?v=rust-concurrency",
  "https://vimeo.com/712390481-microservices",
  "https://twitch.tv/videos/gamedev-daily",
].join("\n");

interface IntakeStationProps {
  onAdd: (url: string) => void;
  onAddAll: (urls: string[]) => void;
  isAddPending: boolean;
  isBulkPending: boolean;
}

export function IntakeStation({
  onAdd,
  onAddAll,
  isAddPending,
  isBulkPending,
}: IntakeStationProps) {
  const [mode, setMode] = useState<"single" | "bulk">("single");
  const [switching, setSwitching] = useState(false);
  const [url, setUrl] = useState("");
  const [bulk, setBulk] = useState("");
  const [queued, setQueued] = useState(false);

  const tabSingle = useRef<HTMLButtonElement>(null);
  const tabBulk = useRef<HTMLButtonElement>(null);
  const pill = useRef<HTMLDivElement>(null);
  const singleInput = useRef<HTMLInputElement>(null);
  const bulkInput = useRef<HTMLTextAreaElement>(null);

  const urls = bulk
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean);

  useLayoutEffect(() => {
    const active = mode === "single" ? tabSingle.current : tabBulk.current;
    if (!active || !pill.current) return;
    pill.current.style.width = `${active.offsetWidth}px`;
    pill.current.style.transform = `translateX(${active.offsetLeft - 3}px)`;
  }, [mode]);

  useEffect(() => {
    const id = setTimeout(() => {
      const active = mode === "single" ? tabSingle.current : tabBulk.current;
      if (!active || !pill.current) return;
      pill.current.style.width = `${active.offsetWidth}px`;
      pill.current.style.transform = `translateX(${active.offsetLeft - 3}px)`;
    }, 50);
    return () => clearTimeout(id);
  }, [mode]);

  const switchTab = (next: "single" | "bulk") => {
    if (next === mode) return;
    setSwitching(true);
    setMode(next);
    setTimeout(() => {
      setSwitching(false);
      (next === "single" ? singleInput : bulkInput).current?.focus();
    }, 150);
  };

  const submitSingle = () => {
    if (!url.trim() || isAddPending) return;
    onAdd(url.trim());
    setUrl("");
    setQueued(true);
    setTimeout(() => setQueued(false), 1400);
  };

  const submitBulk = () => {
    if (!urls.length || isBulkPending) return;
    onAddAll(urls);
    setBulk("");
  };

  return (
    <section className="card">
      <div className={cn("flex items-center justify-between border-b px-6 py-4", "border-border")}>
        <p className="label-mono">Intake Station</p>
        <div aria-label="Intake mode" role="tablist" className="seg-switcher">
          <div className="seg-slider-pill" ref={pill} />
          <button
            ref={tabSingle}
            aria-selected={mode === "single"}
            role="tab"
            tabIndex={mode === "single" ? 0 : -1}
            type="button"
            onClick={() => switchTab("single")}
          >
            Single
          </button>
          <button
            ref={tabBulk}
            aria-selected={mode === "bulk"}
            role="tab"
            tabIndex={mode === "bulk" ? 0 : -1}
            type="button"
            onClick={() => switchTab("bulk")}
          >
            Bulk add
          </button>
        </div>
      </div>

      <div className="intake-panel-container p-6">
        {/* ---- Single mode ---- */}
        <div
          aria-labelledby="tab-single"
          className={cn("intake-tabpanel", mode === "single" && !switching && "active")}
          hidden={mode !== "single"}
          id="panel-single"
          role="tabpanel"
        >
          <label className="label-mono mb-2 block" htmlFor="single-url">
            Video or stream URL
          </label>
          <div className="flex flex-col gap-2 sm:flex-row">
            <div className="input-wrapper">
              <Input
                ref={singleInput}
                aria-label="Video URL"
                autoComplete="off"
                id="single-url"
                maxLength={2048}
                onChange={(event) => setUrl(event.target.value)}
                onKeyDown={(event) => {
                  if (event.key === "Enter") submitSingle();
                }}
                placeholder="https://example.com/video-slug/"
                spellCheck={false}
                value={url}
              />
              <button
                aria-label="Clear input"
                className={cn("input-clear-btn", url.length > 0 && "visible")}
                onClick={() => {
                  setUrl("");
                  singleInput.current?.focus();
                }}
                title="Clear"
                type="button"
              >
                <X className="size-3" strokeWidth={2.5} />
              </button>
            </div>
            <Button
              className="shrink-0"
              disabled={isAddPending || !url.trim()}
              onClick={submitSingle}
            >
              {queued ? <Check className="size-4" /> : <Plus className="size-4" />}
              {queued ? "Queued!" : "Add"}
            </Button>
          </div>
          <p className="mt-2.5 text-xs text-subtle-foreground">
            Supports YouTube, Vimeo, Twitch, and direct video links.
          </p>
        </div>

        {/* ---- Bulk mode ---- */}
        <div
          aria-labelledby="tab-bulk"
          className={cn("intake-tabpanel", mode === "bulk" && !switching && "active")}
          hidden={mode !== "bulk"}
          id="panel-bulk"
          role="tabpanel"
        >
          <div className="mb-2 flex items-center justify-between">
            <label className="label-mono" htmlFor="bulk-urls">
              Paste URLs (one per line)
            </label>
            <Button
              className="h-6 px-2 text-[11px]"
              onClick={() => {
                setBulk(DEMO_BATCH);
                toast("Demo batch populated");
              }}
              size="sm"
              type="button"
              variant="ghost"
            >
              <ClipboardList className="size-3" strokeWidth={2} />
              Paste demo batch
            </Button>
          </div>
          <Textarea
            ref={bulkInput}
            aria-label="Video URLs, one per line"
            className="min-h-32 font-mono text-xs"
            id="bulk-urls"
            maxLength={100000}
            onChange={(event) => setBulk(event.target.value)}
            placeholder={"https://example.com/one/\nhttps://example.com/two/"}
            rows={5}
            value={bulk}
          />
          <div className="mt-3 flex items-center justify-between gap-2">
            <span className="flex items-center gap-1.5 font-mono text-xs text-muted-foreground">
              <span className="bulk-count-badge">{urls.length}</span>
              <span>{urls.length === 1 ? "URL ready" : "URLs detected"}</span>
            </span>
            <div className="flex gap-2">
              <Button disabled={!bulk.trim()} onClick={() => setBulk("")} size="sm" variant="ghost">
                <X className="size-4" />
                Clear
              </Button>
              <Button disabled={isBulkPending || urls.length === 0} onClick={submitBulk}>
                <ClipboardList className="size-4" />
                Add all
              </Button>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
