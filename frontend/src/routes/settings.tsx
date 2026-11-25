import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { createFileRoute } from "@tanstack/react-router";
import {
  ChevronLeft,
  ChevronRight,
  ChevronUp,
  Gauge,
  Globe,
  HardDrive,
  Palette,
  Radar,
  RotateCcw,
  Save,
  SlidersHorizontal,
  Undo2,
} from "lucide-react";
import { toast } from "sonner";
import { AppShell } from "@/components/layout/AppShell";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useTheme } from "@/hooks/use-theme";
import {
  fetchConfig,
  listDirectories,
  pickFolder,
  resetConfigSetting,
  updateConfig,
  type ConfigItem,
  type DirListing,
} from "@/lib/api";

export const Route = createFileRoute("/settings")({
  component: SettingsPage,
});

/** The five stages of the settings pipeline, in order. */
const STAGES = [
  { id: "storage", title: "Storage", icon: HardDrive },
  { id: "performance", title: "Performance", icon: Gauge },
  { id: "network", title: "Network", icon: Globe },
  { id: "crawler", title: "Crawler", icon: Radar },
  { id: "system", title: "System & Appearance", icon: Palette },
] as const;

type StageId = (typeof STAGES)[number]["id"];

/** Plain-language explanation shown under each control. */
const HINTS: Record<string, string> = {
  DOWNLOAD_DIR: "where finished files are written",
  ACTIVE_DOWNLOAD_LIMIT: "downloads running at the same time",
  PARALLEL_SEGMENTS: "segments fetched per file",
  MAX_CONCURRENT_CONNECTIONS: "total sockets across every download",
  REQUEST_TIMEOUT: "seconds before a request is given up on",
  USER_AGENT: "sent with every outbound request",
  CRAWLER_MAX_PAGES: "pages visited per crawl session",
  CRAWLER_MAX_URLS: "urls collected per crawl",
};

function SettingsPage() {
  const { theme, setTheme } = useTheme();
  const [config, setConfig] = useState<ConfigItem[]>([]);
  const [saved, setSaved] = useState<ConfigItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [stage, setStage] = useState<StageId>("storage");
  const [flash, setFlash] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetchConfig()
      .then((data) => {
        if (cancelled) return;
        const items = data.settings ?? [];
        setConfig(items);
        setSaved(items);
      })
      .catch(() => {
        if (!cancelled) toast.error("Couldn't load backend settings");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const savedByKey = useMemo(() => {
    const map = new Map<string, ConfigItem>();
    saved.forEach((item) => map.set(item.key, item));
    return map;
  }, [saved]);

  const pending = useMemo(
    () =>
      config.filter((item) => {
        const previous = savedByKey.get(item.key);
        return previous ? previous.value !== item.value : false;
      }),
    [config, savedByKey],
  );
  const dirty = pending.length > 0;

  const updateItem = useCallback((key: string, value: string) => {
    setConfig((prev) => prev.map((item) => (item.key === key ? { ...item, value } : item)));
  }, []);

  // Warn before a reload or tab close would drop unsaved edits.
  useEffect(() => {
    if (!dirty) return;
    const handler = (event: BeforeUnloadEvent) => event.preventDefault();
    window.addEventListener("beforeunload", handler);
    return () => window.removeEventListener("beforeunload", handler);
  }, [dirty]);

  const highlight = useCallback((target: string) => {
    setFlash(target);
    window.setTimeout(() => setFlash(null), 500);
  }, []);

  const handleSave = async () => {
    setSaving(true);
    try {
      // Only send what actually changed, so app_settings keeps holding
      // overrides rather than a row per setting.
      const updates: Record<string, string> = {};
      pending.forEach((item) => {
        updates[item.key] = item.value;
      });
      const data = await updateConfig(updates);
      const items = data.settings ?? [];
      setConfig(items);
      setSaved(items);
      toast.success("Settings saved");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Failed to save settings");
    } finally {
      setSaving(false);
    }
  };

  const handleDiscard = () => {
    setConfig(saved);
    toast("Changes discarded");
  };

  const handleResetAll = () => {
    // Stage every field back to its default; Save persists them.
    setConfig((prev) => prev.map((item) => ({ ...item, value: item.default })));
    highlight("budget");
    highlight("storage");
    toast("Reset all settings to defaults");
  };

  const handleResetOne = async (key: string) => {
    try {
      const data = await resetConfigSetting(key);
      const items = data.settings ?? [];
      setConfig(items);
      setSaved(items);
      toast.success("Reset to default");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Failed to reset setting");
    }
  };

  const advanced = config.find((item) => item.key === "DATABASE_URL");
  const editable = config.filter((item) => item.key !== "DATABASE_URL");

  const valueOf = useCallback(
    (key: string) => config.find((item) => item.key === key)?.value ?? "",
    [config],
  );

  // Mirrors segments_for_downloads() in src/core/config.py so the dock never
  // promises a socket budget the backend will not honour.
  const budget = useMemo(() => {
    const num = (key: string) => {
      const parsed = parseInt(valueOf(key), 10);
      return Number.isFinite(parsed) ? parsed : 0;
    };
    const files = num("ACTIVE_DOWNLOAD_LIMIT");
    const requested = num("PARALLEL_SEGMENTS");
    const cap = num("MAX_CONCURRENT_CONNECTIONS");
    if (!files || !requested || !cap) return null;

    const perFile = Math.max(1, Math.min(requested, Math.floor(cap / files)));
    const total = perFile * files;
    const trimmed = perFile < requested;

    return {
      calc: `${files} ${files === 1 ? "file" : "files"} × ${perFile} ${
        perFile === 1 ? "segment" : "segments"
      } = ${total} sockets`,
      why: trimmed
        ? `The ${cap}-socket cap trims your ${requested} segments per file down to ${perFile}.`
        : `Within the ${cap}-socket cap.`,
    };
  }, [valueOf]);

  const stageIndex = STAGES.findIndex((s) => s.id === stage);
  const itemsFor = (id: string) => editable.filter((item) => item.group === id);

  return (
    <AppShell
      stage
      title="Settings"
      subtitle="Manage your app"
      actions={
        <Button
          type="button"
          variant="outline"
          size="sm"
          onClick={handleResetAll}
          disabled={saving || !config.some((item) => item.value !== item.default)}
          title="Reset all rows to factory defaults"
        >
          <RotateCcw className="mr-2 h-3.5 w-3.5" />
          Reset all to defaults
        </Button>
      }
    >
      <PipelineBar
        stage={stage}
        onStage={setStage}
        dirty={dirty}
        pendingKeys={pending.map((p) => p.key)}
      />

      <div className="stage-dock-layout">
        <div className="stage-area">
          <div className="stage-card">
            {loading ? (
              <p className="m-0 text-sm text-muted-foreground">Loading…</p>
            ) : (
              <>
                <div className="stage-panes-wrapper">
                  {STAGES.map((s) => {
                    const Icon = s.icon;
                    const items = itemsFor(s.id);
                    return (
                      <div
                        key={s.id}
                        id={`pane-${s.id}`}
                        role="tabpanel"
                        aria-labelledby={`tab-btn-${stageIndex}`}
                        hidden={s.id !== stage}
                        className={[
                          "stage-pane",
                          s.id === stage ? "active" : "",
                          stageIndex > 0 && s.id === stage ? "slide-left" : "",
                        ].join(" ")}
                      >
                        <h2 className="flex items-center gap-2 text-base font-medium">
                          <Icon className="h-4 w-4 text-muted-foreground" strokeWidth={1.75} />
                          {s.title}
                        </h2>

                        {s.id === "storage" && (
                          <div className="rows">
                            {items
                              .filter((i) => i.key === "DOWNLOAD_DIR")
                              .map((item) => (
                                <DirectoryRow
                                  key={item.key}
                                  item={item}
                                  original={savedByKey.get(item.key)?.value}
                                  onChange={updateItem}
                                  onReset={handleResetOne}
                                  onBrowse={() => highlight("storage")}
                                />
                              ))}
                          </div>
                        )}

                        {s.id === "performance" && (
                          <>
                            <div className="rows">
                              {items.map((item) => (
                                <NumberRow
                                  key={item.key}
                                  item={item}
                                  original={savedByKey.get(item.key)?.value}
                                  onChange={updateItem}
                                  onReset={handleResetOne}
                                  onAdjust={() => highlight("budget")}
                                />
                              ))}
                            </div>
                            {budget && (
                              <div className="mt-4 rounded-lg border border-border bg-surface p-3">
                                <p className="m-0 font-mono text-xs font-semibold text-primary">
                                  {budget.calc}
                                </p>
                                <p className="m-0 mt-1.5 text-xs text-muted-foreground">
                                  {budget.why}
                                </p>
                              </div>
                            )}
                          </>
                        )}

                        {s.id === "network" && (
                          <div className="rows">
                            {items.map((item) =>
                              item.type === "int" ? (
                                <NumberRow
                                  key={item.key}
                                  item={item}
                                  original={savedByKey.get(item.key)?.value}
                                  onChange={updateItem}
                                  onReset={handleResetOne}
                                />
                              ) : (
                                <TextRow
                                  key={item.key}
                                  item={item}
                                  original={savedByKey.get(item.key)?.value}
                                  onChange={updateItem}
                                  onReset={handleResetOne}
                                />
                              ),
                            )}
                          </div>
                        )}

                        {s.id === "crawler" && (
                          <div className="rows">
                            {items.map((item) => (
                              <NumberRow
                                key={item.key}
                                item={item}
                                original={savedByKey.get(item.key)?.value}
                                onChange={updateItem}
                                onReset={handleResetOne}
                              />
                            ))}
                          </div>
                        )}

                        {s.id === "system" && (
                          <>
                            <div className="flex items-center justify-between gap-4 py-3">
                              <span className="text-sm font-medium">Theme mode</span>
                              <ThemeToggle theme={theme} setTheme={setTheme} />
                            </div>
                            {advanced && (
                              <div className="mt-3 rounded-lg border border-border bg-surface p-3">
                                <div className="flex items-center justify-between gap-4">
                                  <span className="text-sm font-medium">Advanced</span>
                                  <span className="restart-badge">locked</span>
                                </div>
                                <p className="m-0 mt-2 break-all font-mono text-xs text-muted-foreground">
                                  {advanced.value}
                                </p>
                              </div>
                            )}
                          </>
                        )}
                      </div>
                    );
                  })}
                </div>

                <div className="stage-nav-footer">
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => setStage(STAGES[Math.max(0, stageIndex - 1)].id)}
                    disabled={stageIndex === 0}
                  >
                    <ChevronLeft className="mr-1.5 h-4 w-4" />
                    Previous Step
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => setStage(STAGES[Math.min(STAGES.length - 1, stageIndex + 1)].id)}
                    disabled={stageIndex === STAGES.length - 1}
                  >
                    Next Step
                    <ChevronRight className="ml-1.5 h-4 w-4" />
                  </Button>
                </div>
              </>
            )}
          </div>
        </div>

        <aside className="summary-dock">
          <div className="summary-dock-header">
            <div className="summary-dock-title">
              <SlidersHorizontal className="h-3.5 w-3.5" />
              Live Pipeline Dock
            </div>
            <span className="flex items-center gap-1.5 text-xs text-muted-foreground">
              <span className="status-beacon" />
              Active
            </span>
          </div>

          <div className="summary-dock-body">
            <div className={["dock-card", flash === "budget" ? "highlight" : ""].join(" ")}>
              <div className="dock-card-label">Socket Math &amp; Budget</div>
              <div className="dock-card-val font-semibold text-primary">{budget?.calc ?? "—"}</div>
              {budget && <p className="m-0 mt-1.5 text-xs text-muted-foreground">{budget.why}</p>}
            </div>

            <div className={["dock-card", flash === "storage" ? "highlight" : ""].join(" ")}>
              <div className="dock-card-label">Storage Target</div>
              <div className="dock-card-val">{valueOf("DOWNLOAD_DIR") || "—"}</div>
            </div>

            <div className="dock-card">
              <div className="dock-card-label">
                <span>Database URI Status</span>
                <span className="restart-badge">locked</span>
              </div>
              <div className="dock-card-val text-xs text-muted-foreground">
                {advanced?.value ?? "—"}
              </div>
            </div>

            <div className="dock-card">
              <div className="dock-card-label">Runtime Build</div>
              <div className="dock-card-val text-xs text-muted-foreground">
                FastAPI + SQLite + React 19
              </div>
            </div>
          </div>

          <div className="dock-actions flex-col gap-2">
            <Button
              type="button"
              className="w-full"
              disabled={saving || !dirty}
              onClick={handleSave}
            >
              <Save className="mr-2 h-4 w-4" />
              {saving ? "Saving…" : "Save"}
            </Button>
            <Button
              type="button"
              variant="ghost"
              className="w-full"
              hidden={!dirty}
              onClick={handleDiscard}
            >
              <Undo2 className="mr-2 h-4 w-4" />
              Discard
            </Button>
          </div>
        </aside>
      </div>
    </AppShell>
  );
}

/** Horizontal stepper across the five stages, with a gliding active pill. */
function PipelineBar({
  stage,
  onStage,
  dirty,
  pendingKeys,
}: {
  stage: StageId;
  onStage: (stage: StageId) => void;
  dirty: boolean;
  pendingKeys: string[];
}) {
  const groupRef = useRef<HTMLDivElement>(null);
  const pillRef = useRef<HTMLDivElement>(null);

  const movePill = useCallback(() => {
    const active = groupRef.current?.querySelector<HTMLElement>(`[data-stage="${stage}"]`);
    const parent = groupRef.current;
    if (!active || !parent || !pillRef.current) return;
    const parentRect = parent.getBoundingClientRect();
    const tabRect = active.getBoundingClientRect();
    if (tabRect.width === 0) return;
    pillRef.current.style.width = `${tabRect.width}px`;
    pillRef.current.style.transform = `translateX(${tabRect.left - parentRect.left}px)`;
  }, [stage]);

  useLayoutEffect(movePill, [movePill]);

  useEffect(() => {
    const timeout = setTimeout(movePill, 0);
    return () => clearTimeout(timeout);
  }, [stage, movePill]);

  return (
    <div className="pipeline-bar-wrapper">
      <div
        ref={groupRef}
        role="tablist"
        aria-label="Settings Pipeline"
        className="pipeline-bar"
        id="pipeline-tabs"
      >
        <div className="tab-indicator" ref={pillRef} id="tab-pill" />
        {STAGES.map((s, index) => {
          const Icon = s.icon;
          const stageDirty = s.id === "performance" && dirty && pendingKeys.length > 0;
          return (
            <div key={s.id} className="flex items-center gap-2">
              {index > 0 && <span className="step-sep">/</span>}
              <button
                type="button"
                role="tab"
                id={`tab-btn-${index}`}
                data-stage={s.id}
                aria-selected={s.id === stage}
                aria-label={stageDirty ? `${s.title} has unsaved changes` : undefined}
                onClick={() => onStage(s.id)}
                className={["step-tab", s.id === stage ? "active" : ""].join(" ")}
              >
                <span className="step-num">{index + 1}</span>
                <Icon className="h-[0.9375rem] w-[0.9375rem]" strokeWidth={1.75} />
                <span>{s.title}</span>
                {stageDirty && (
                  <span className="h-1.5 w-1.5 rounded-full bg-warning" aria-hidden="true" />
                )}
              </button>
            </div>
          );
        })}
      </div>
    </div>
  );
}

/** Segmented light/dark toggle with a sliding pill. */
function ThemeToggle({
  theme,
  setTheme,
}: {
  theme: "light" | "dark";
  setTheme: (theme: "light" | "dark") => void;
}) {
  const groupRef = useRef<HTMLDivElement>(null);
  const pillRef = useRef<HTMLDivElement>(null);

  const movePill = useCallback(() => {
    const active = groupRef.current?.querySelector<HTMLElement>(`[data-theme="${theme}"]`);
    const parent = groupRef.current;
    if (!active || !parent || !pillRef.current) return;
    const parentRect = parent.getBoundingClientRect();
    const btnRect = active.getBoundingClientRect();
    if (btnRect.width === 0) return;
    pillRef.current.style.width = `${btnRect.width}px`;
    pillRef.current.style.transform = `translateX(${btnRect.left - parentRect.left - 3}px)`;
  }, [theme]);

  useLayoutEffect(movePill, [movePill]);

  useEffect(() => {
    const timeout = setTimeout(movePill, 0);
    return () => clearTimeout(timeout);
  }, [movePill]);

  return (
    <div
      ref={groupRef}
      role="group"
      aria-label="Theme mode"
      className="relative inline-flex rounded-lg border border-border bg-surface p-[0.1875rem]"
    >
      <div className="seg-pill" ref={pillRef} id="seg-pill" />
      {(["light", "dark"] as const).map((option) => (
        <button
          key={option}
          type="button"
          data-theme={option}
          aria-pressed={theme === option}
          onClick={() => setTheme(option)}
          className={[
            "relative z-[2] cursor-pointer rounded-[calc(var(--radius-lg)-2px)] border-0 bg-transparent px-[0.85rem] py-[0.35rem] font-sans text-[0.8125rem] font-medium capitalize transition-colors duration-200",
            theme === option ? "text-foreground" : "text-muted-foreground hover:text-foreground",
          ].join(" ")}
        >
          {option}
        </button>
      ))}
    </div>
  );
}

/** Integer setting with a number box, a slider and a live unit label. */
function NumberRow({
  item,
  original,
  onChange,
  onReset,
  onAdjust,
}: {
  item: ConfigItem;
  original?: string;
  onChange: (key: string, value: string) => void;
  onReset: (key: string) => void;
  onAdjust?: () => void;
}) {
  const rangeRef = useRef<HTMLInputElement>(null);
  const modified = original !== undefined && original !== item.value;
  const current = Number(item.value);
  const min = Number(item.min ?? 0);
  const max = Number(item.max ?? 100);
  const step = Number(item.step ?? 1);

  const syncRange = useCallback(
    (value: number) => {
      const el = rangeRef.current;
      if (!el) return;
      el.style.setProperty("--pct", `${((value - min) / (max - min)) * 100}%`);
    },
    [min, max],
  );

  useLayoutEffect(() => {
    syncRange(current);
  }, [current, syncRange]);

  return (
    <div className="row py-4 first:pt-0 last:pb-0">
      <div className="row-head grid grid-cols-[1fr_auto] items-baseline gap-x-6">
        <label htmlFor={`config-${item.key}`} className="cursor-pointer text-sm font-medium">
          {item.label}
        </label>
        <span className="row-value flex items-center gap-2">
          <input
            id={`config-${item.key}`}
            type="number"
            value={item.value}
            min={min}
            max={max}
            step={step}
            onChange={(event) => {
              onChange(item.key, event.target.value);
              onAdjust?.();
            }}
            className="num w-12 rounded bg-transparent p-0 text-right font-mono text-sm tabular-nums text-foreground transition-colors hover:bg-muted focus:bg-muted focus:outline-none focus-visible:shadow-[0_0_0_2px_var(--color-ring)]"
          />
          <span className="unit w-[4.5rem] text-xs text-muted-foreground">{item.unit}</span>
          <span className="reset-slot inline-flex w-6">
            {modified && (
              <Button
                type="button"
                variant="ghost"
                size="icon"
                className="h-6 w-6 rounded"
                aria-label={`Reset ${item.label} to default`}
                title="Reset this field"
                onClick={() => onReset(item.key)}
              >
                <RotateCcw className="h-3.5 w-3.5" />
              </Button>
            )}
          </span>
        </span>
      </div>
      <input
        ref={rangeRef}
        type="range"
        aria-label={item.label}
        value={item.value}
        min={min}
        max={max}
        step={step}
        onChange={(event) => {
          onChange(item.key, event.target.value);
          onAdjust?.();
        }}
        className="range mt-3 h-1.5 w-full cursor-pointer appearance-none rounded-full bg-border"
      />
      <div className="row-foot mt-2 flex items-baseline justify-between gap-4">
        {HINTS[item.key] && (
          <p className="hint m-0 text-xs text-muted-foreground">{HINTS[item.key]}</p>
        )}
        <p className="was m-0 whitespace-nowrap text-xs text-muted-foreground" hidden={!modified}>
          {modified ? `was ${original}` : ""}
        </p>
      </div>
    </div>
  );
}

/** Free-text setting. */
function TextRow({
  item,
  original,
  onChange,
  onReset,
}: {
  item: ConfigItem;
  original?: string;
  onChange: (key: string, value: string) => void;
  onReset: (key: string) => void;
}) {
  const modified = original !== undefined && original !== item.value;

  return (
    <div className="row py-4 first:pt-0 last:pb-0">
      <div className="row-head grid grid-cols-[1fr_auto] items-baseline gap-x-6">
        <label htmlFor={`config-${item.key}`} className="cursor-pointer text-sm font-medium">
          {item.label}
        </label>
        <span className="reset-slot inline-flex w-6">
          {modified && (
            <Button
              type="button"
              variant="ghost"
              size="icon"
              className="h-6 w-6 rounded"
              aria-label={`Reset ${item.label} to default`}
              title="Reset this field"
              onClick={() => onReset(item.key)}
            >
              <RotateCcw className="h-3.5 w-3.5" />
            </Button>
          )}
        </span>
      </div>
      <Input
        id={`config-${item.key}`}
        name={`config-${item.key}`}
        value={item.value}
        spellCheck={false}
        onChange={(event) => onChange(item.key, event.target.value)}
        className="mt-2 font-mono text-xs"
      />
      <div className="row-foot mt-2 flex items-baseline justify-between gap-4">
        {HINTS[item.key] && (
          <p className="hint m-0 text-xs text-muted-foreground">{HINTS[item.key]}</p>
        )}
        <p className="was m-0 whitespace-nowrap text-xs text-muted-foreground" hidden={!modified}>
          {modified ? `was ${original}` : ""}
        </p>
      </div>
    </div>
  );
}

/** Download directory with a Browse button that opens the OS folder chooser
 *  (via the local backend) and falls back to a server-side navigator. */
function DirectoryRow({
  item,
  original,
  onChange,
  onReset,
  onBrowse,
}: {
  item: ConfigItem;
  original?: string;
  onChange: (key: string, value: string) => void;
  onReset: (key: string) => void;
  onBrowse: () => void;
}) {
  const [open, setOpen] = useState(false);
  const [listing, setListing] = useState<DirListing | null>(null);
  const [loading, setLoading] = useState(false);
  const nativeUnavailable = useRef(false);
  const modified = original !== undefined && original !== item.value;

  const load = async (path: string) => {
    setLoading(true);
    try {
      setListing(await listDirectories(path));
    } catch {
      setListing(null);
    } finally {
      setLoading(false);
    }
  };

  const openNavigator = () => {
    setOpen(true);
    void load(item.value || "~");
  };

  const browse = async () => {
    if (open) {
      setOpen(false);
      return;
    }
    if (!nativeUnavailable.current) {
      try {
        const { path } = await pickFolder();
        if (path) {
          onChange(item.key, path);
          onBrowse();
          return;
        }
        // A null path means the dialog was cancelled; leave the field alone.
        if (path === null) return;
      } catch {
        // Not available (Docker, remote, headless): remember and use the list.
        nativeUnavailable.current = true;
      }
    }
    openNavigator();
  };

  const select = (path: string) => {
    onChange(item.key, path);
    setOpen(false);
    onBrowse();
  };

  return (
    <div className="row py-4 first:pt-0 last:pb-0">
      <div className="row-head grid grid-cols-[1fr_auto] items-baseline gap-x-6">
        <label htmlFor={`config-${item.key}`} className="cursor-pointer text-sm font-medium">
          {item.label}
        </label>
        <span className="reset-slot inline-flex w-6">
          {modified && (
            <Button
              type="button"
              variant="ghost"
              size="icon"
              className="h-6 w-6 rounded"
              aria-label={`Reset ${item.label} to default`}
              title="Reset this field"
              onClick={() => onReset(item.key)}
            >
              <RotateCcw className="h-3.5 w-3.5" />
            </Button>
          )}
        </span>
      </div>
      <div className="text-input-group mt-2 flex items-center gap-2">
        <Input
          id={`config-${item.key}`}
          name={`config-${item.key}`}
          value={item.value}
          spellCheck={false}
          onChange={(event) => onChange(item.key, event.target.value)}
          className="font-mono text-xs"
        />
        <Button
          type="button"
          variant="outline"
          size="sm"
          className="shrink-0"
          onClick={() => void browse()}
        >
          Browse…
        </Button>
      </div>
      {open && (
        <div className="mt-2 rounded-lg border border-border bg-card">
          <div className="flex items-center gap-2 border-b border-border px-2 py-1.5">
            <Button
              type="button"
              variant="ghost"
              size="icon"
              className="h-6 w-6 shrink-0 rounded"
              aria-label="Parent folder"
              disabled={!listing || listing.parent === listing.path}
              onClick={() => listing && void load(listing.parent)}
            >
              <ChevronUp className="h-4 w-4" />
            </Button>
            <span className="truncate font-mono text-xs" title={listing?.path}>
              {loading ? "Loading…" : (listing?.path ?? "Unavailable")}
            </span>
          </div>
          <div className="max-h-48 overflow-y-auto p-1">
            {loading ? (
              <p className="p-2 text-xs text-muted-foreground">Loading…</p>
            ) : !listing ? (
              <p className="p-2 text-xs text-muted-foreground">Can't read this folder.</p>
            ) : listing.dirs.length === 0 ? (
              <p className="p-2 text-xs text-muted-foreground">No subdirectories</p>
            ) : (
              listing.dirs.map((dir) => (
                <button
                  key={dir}
                  type="button"
                  onClick={() => void load(dir)}
                  className="block w-full truncate rounded px-2 py-1 text-left font-mono text-xs hover:bg-muted"
                >
                  {dir}
                </button>
              ))
            )}
          </div>
          <div className="flex justify-end gap-2 border-t border-border p-1.5">
            <Button type="button" variant="ghost" size="sm" onClick={() => setOpen(false)}>
              Cancel
            </Button>
            <Button
              type="button"
              size="sm"
              disabled={!listing || loading}
              onClick={() => listing && select(listing.path)}
            >
              Use this folder
            </Button>
          </div>
        </div>
      )}
      <div className="row-foot mt-2 flex items-baseline justify-between gap-4">
        {HINTS[item.key] && (
          <p className="hint m-0 text-xs text-muted-foreground">{HINTS[item.key]}</p>
        )}
        <p className="was m-0 whitespace-nowrap text-xs text-muted-foreground" hidden={!modified}>
          {modified ? `was ${original}` : ""}
        </p>
      </div>
    </div>
  );
}

export default SettingsPage;
