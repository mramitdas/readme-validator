import { useEffect, useMemo, useState } from "react";
import { createFileRoute } from "@tanstack/react-router";
import { RotateCcw, Save, Undo2 } from "lucide-react";
import { toast } from "sonner";
import { AppShell } from "@/components/layout/AppShell";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Slider } from "@/components/ui/slider";
import { useTheme } from "@/hooks/use-theme";
import {
  fetchConfig,
  resetConfigSetting,
  updateConfig,
  type ConfigItem,
} from "@/lib/api";

export const Route = createFileRoute("/settings")({
  component: SettingsPage,
});

// Section order and headings. The backend tags every setting with a `group`,
// so a setting added there shows up here automatically.
const SECTIONS = [
  { id: "storage", title: "Storage" },
  { id: "performance", title: "Performance" },
  { id: "network", title: "Network" },
  { id: "crawler", title: "Crawler" },
];

const PERFORMANCE_KEYS = [
  "ACTIVE_DOWNLOAD_LIMIT",
  "PARALLEL_SEGMENTS",
  "MAX_CONCURRENT_CONNECTIONS",
];

function SettingsPage() {
  const { theme, setTheme } = useTheme();
  const [config, setConfig] = useState<ConfigItem[]>([]);
  const [saved, setSaved] = useState<ConfigItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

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

  const updateItem = (key: string, value: string) => {
    setConfig((prev) => prev.map((item) => (item.key === key ? { ...item, value } : item)));
  };

  // Warn before a reload or tab close would drop unsaved edits.
  useEffect(() => {
    if (!dirty) return;
    const handler = (event: BeforeUnloadEvent) => {
      event.preventDefault();
    };
    window.addEventListener("beforeunload", handler);
    return () => window.removeEventListener("beforeunload", handler);
  }, [dirty]);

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
  };

  const handleResetOne = (key: string) => {
    setConfig((prev) =>
      prev.map((item) => (item.key === key ? { ...item, value: item.default } : item)),
    );
  };

  const advanced = config.find((item) => item.key === "DATABASE_URL");
  const editable = config.filter((item) => item.key !== "DATABASE_URL");

  return (
    <AppShell
      title="Settings"
      subtitle="Manage your app"
      actions={
        <div className="flex items-center gap-2">
          {dirty && (
            <Button type="button" variant="ghost" onClick={handleDiscard} disabled={saving}>
              <Undo2 className="mr-2 h-4 w-4" />
              Discard
            </Button>
          )}
          <Button type="button" disabled={saving || !dirty} onClick={handleSave}>
            <Save className="mr-2 h-4 w-4" />
            {saving ? "Saving…" : "Save"}
          </Button>
        </div>
      }
    >
      <div className="mx-auto max-w-2xl">
        {loading ? (
          <div className="panel p-5">
            <p className="text-sm text-muted-foreground">Loading…</p>
          </div>
        ) : (
          <div className="divide-y divide-border">
            {SECTIONS.map((section) => {
              const items = editable.filter((item) => item.group === section.id);
              if (items.length === 0) return null;
              return (
                <section key={section.id} className="py-6 first:pt-0">
                  <h2 className="text-base font-medium">{section.title}</h2>
                  <div className="mt-1 space-y-1">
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
                  {section.id === "performance" && <BudgetNote config={config} />}
                </section>
              );
            })}

            <section className="py-6">
              <h2 className="text-base font-medium">Appearance</h2>
              <div className="mt-3 flex items-center gap-3">
                <span className="text-sm text-muted-foreground">Theme</span>
                <div className="inline-flex rounded-lg border border-border p-0.5">
                  {(["light", "dark"] as const).map((option) => (
                    <button
                      key={option}
                      type="button"
                      onClick={() => setTheme(option)}
                      aria-pressed={theme === option}
                      className={
                        theme === option
                          ? "rounded-md bg-primary px-3 py-1 text-sm capitalize text-primary-foreground"
                          : "rounded-md px-3 py-1 text-sm capitalize text-muted-foreground hover:text-foreground"
                      }
                    >
                      {option}
                    </button>
                  ))}
                </div>
              </div>
            </section>

            {advanced && (
              <section className="py-6">
                <div className="flex flex-wrap items-baseline justify-between gap-2">
                  <h2 className="text-base font-medium">Advanced</h2>
                  <span className="text-xs uppercase tracking-wide text-muted-foreground">
                    restart required
                  </span>
                </div>
                <p className="mt-2 font-mono text-xs text-muted-foreground">
                  {advanced.value}
                </p>
              </section>
            )}
          </div>
        )}

        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-border py-5">
          <p className="text-xs text-muted-foreground">
            SwiftGrab v0.1.0 · FastAPI + SQLite + React 19
          </p>
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={handleResetAll}
            disabled={saving || !config.some((item) => item.value !== item.default)}
          >
            <RotateCcw className="mr-2 h-3.5 w-3.5" />
            Reset all to defaults
          </Button>
        </div>
      </div>
    </AppShell>
  );
}

/**
 * Explains what the three performance numbers actually mean together: the
 * connection cap is split across the files running at once, which can trim
 * the requested segment count. Mirrors `segments_for_downloads` in
 * src/core/config.py.
 */
function BudgetNote({ config }: { config: ConfigItem[] }) {
  const read = (key: string) => {
    const item = config.find((entry) => entry.key === key);
    const parsed = item ? parseInt(item.value, 10) : NaN;
    return Number.isFinite(parsed) ? parsed : 0;
  };

  const files = read("ACTIVE_DOWNLOAD_LIMIT");
  const requested = read("PARALLEL_SEGMENTS");
  const cap = read("MAX_CONCURRENT_CONNECTIONS");
  if (!files || !requested || !cap) return null;

  const perFile = Math.max(1, Math.min(requested, Math.floor(cap / files)));
  const total = perFile * files;
  const trimmed = perFile < requested;

  return (
    <div className="mt-4 rounded-lg border border-border bg-surface px-4 py-3">
      <p className="font-mono text-sm">
        {files} {files === 1 ? "file" : "files"} × {perFile}{" "}
        {perFile === 1 ? "segment" : "segments"} = {total} sockets
      </p>
      <p className="mt-1 text-xs text-muted-foreground">
        {trimmed
          ? `The ${cap}-socket cap trims your ${requested} segments per file down to ${perFile}.`
          : `Within the ${cap}-socket cap.`}
      </p>
    </div>
  );
}

function NumberRow({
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
  const min = item.min ?? 1;
  const max = item.max ?? 100;
  const parsed = parseInt(item.value, 10);
  const current = Number.isFinite(parsed) ? Math.min(max, Math.max(min, parsed)) : min;
  const modified = original !== undefined && original !== item.value;

  return (
    <div className="py-3.5">
      <div className="flex items-baseline justify-between gap-4">
        <label htmlFor={`config-${item.key}`} className="text-sm">
          {item.label}
        </label>
        <div className="flex items-baseline gap-1.5">
          <input
            id={`config-${item.key}`}
            name={`config-${item.key}`}
            type="number"
            inputMode="numeric"
            value={item.value}
            min={min}
            max={max}
            step={item.step ?? 1}
            onChange={(event) => onChange(item.key, event.target.value)}
            className="w-14 border-0 bg-transparent p-0 text-right font-mono text-sm tabular-nums focus-visible:outline-none focus-visible:ring-0"
          />
          <span className="w-12 text-xs text-muted-foreground">{item.unit}</span>
          {modified && (
            <Button
              type="button"
              variant="ghost"
              size="icon"
              className="h-6 w-6"
              aria-label={`Reset ${item.label} to default`}
              title="Reset to default"
              onClick={() => onReset(item.key)}
            >
              <RotateCcw className="h-3.5 w-3.5" />
            </Button>
          )}
        </div>
      </div>
      <Slider
        className="mt-3"
        value={[current]}
        min={min}
        max={max}
        step={item.step ?? 1}
        thumbAriaLabel={item.label}
        onValueChange={([value]) => onChange(item.key, String(value))}
      />
      {modified && (
        <p className="mt-1.5 text-xs text-muted-foreground">default {item.default}</p>
      )}
    </div>
  );
}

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
    <div className="py-3.5">
      <div className="flex items-baseline justify-between gap-4">
        <label htmlFor={`config-${item.key}`} className="text-sm">
          {item.label}
        </label>
        {modified && (
          <Button
            type="button"
            variant="ghost"
            size="icon"
            className="h-6 w-6"
            aria-label={`Reset ${item.label} to default`}
            title="Reset to default"
            onClick={() => onReset(item.key)}
          >
            <RotateCcw className="h-3.5 w-3.5" />
          </Button>
        )}
      </div>
      <Input
        id={`config-${item.key}`}
        name={`config-${item.key}`}
        value={item.value}
        onChange={(event) => onChange(item.key, event.target.value)}
        className="mt-2 font-mono text-xs"
      />
      {modified && (
        <p className="mt-1.5 text-xs text-muted-foreground">default {item.default}</p>
      )}
    </div>
  );
}

export default SettingsPage;
