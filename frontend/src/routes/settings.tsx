import { useEffect, useMemo, useState } from "react";
import { createFileRoute } from "@tanstack/react-router";
import { Minus, Plus, RotateCcw, Save } from "lucide-react";
import { toast } from "sonner";
import { AppShell } from "@/components/layout/AppShell";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { cn } from "@/lib/utils";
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

// Panel order and headings. The backend tags every setting with a `group`,
// so a setting added there shows up here automatically.
const GROUPS = [
  { id: "downloads", title: "Downloads" },
  { id: "network", title: "Network" },
  { id: "crawler", title: "Crawler" },
];

// Short explanation under each field label.
const HINTS: Record<string, string> = {
  DOWNLOAD_DIR: "where finished files are written",
  ACTIVE_DOWNLOAD_LIMIT: "files at once",
  PARALLEL_SEGMENTS: "segments per file",
  MAX_CONCURRENT_CONNECTIONS: "global socket cap",
  REQUEST_TIMEOUT: "seconds per request",
  USER_AGENT: "sent with every outbound request",
  CRAWLER_MAX_PAGES: "pages per crawl",
  CRAWLER_MAX_URLS: "urls per crawl",
};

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

  const byKey = useMemo(() => {
    const map = new Map<string, ConfigItem>();
    config.forEach((item) => map.set(item.key, item));
    return map;
  }, [config]);

  const savedByKey = useMemo(() => {
    const map = new Map<string, ConfigItem>();
    saved.forEach((item) => map.set(item.key, item));
    return map;
  }, [saved]);

  const dirty = config.some((item) => {
    const previous = savedByKey.get(item.key);
    return previous ? previous.value !== item.value : false;
  });

  const anyOverridden = config.some((item) => item.value !== item.default);

  const updateItem = (key: string, value: string) => {
    setConfig((prev) => prev.map((item) => (item.key === key ? { ...item, value } : item)));
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      // Only send what actually changed, so app_settings keeps holding
      // overrides rather than a row per setting.
      const updates: Record<string, string> = {};
      config.forEach((item) => {
        const previous = savedByKey.get(item.key);
        if (previous && previous.value !== item.value) {
          updates[item.key] = item.value;
        }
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

  const handleResetAll = async () => {
    setSaving(true);
    try {
      const overridden = config.filter((item) => item.value !== item.default);
      for (const item of overridden) {
        await resetConfigSetting(item.key);
      }
      const data = await fetchConfig();
      const items = data.settings ?? [];
      setConfig(items);
      setSaved(items);
      toast.success("Settings reset to defaults");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Failed to reset settings");
    } finally {
      setSaving(false);
    }
  };

  const handleResetOne = async (key: string) => {
    try {
      const data = await resetConfigSetting(key);
      const items = data.settings ?? [];
      setConfig(items);
      setSaved(items);
      toast.success("Setting reset to default");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Failed to reset setting");
    }
  };

  const advanced = byKey.get("DATABASE_URL");
  const editable = config.filter((item) => item.key !== "DATABASE_URL");

  return (
    <AppShell
      title="Settings"
      subtitle="Manage your app"
      actions={
        <div className="flex items-center gap-2">
          <Button
            type="button"
            variant="outline"
            disabled={saving || !anyOverridden}
            onClick={handleResetAll}
          >
            <RotateCcw className="mr-2 h-4 w-4" />
            Reset all
          </Button>
          <Button type="button" disabled={saving || !dirty} onClick={handleSave}>
            <Save className="mr-2 h-4 w-4" />
            {saving ? "Saving…" : "Save"}
          </Button>
        </div>
      }
    >
      <div className="mx-auto max-w-3xl space-y-4">
        {loading ? (
          <div className="panel p-5">
            <p className="text-sm text-muted-foreground">Loading…</p>
          </div>
        ) : (
          <>
            {GROUPS.map((group) => {
              const items = editable.filter((item) => item.group === group.id);
              if (items.length === 0) return null;
              return (
                <section key={group.id} className="panel p-5">
                  <h2 className="label-mono">{group.title}</h2>
                  <div className="mt-4 grid gap-5 sm:grid-cols-2">
                    {items.map((item) => (
                      <SettingsField
                        key={item.key}
                        item={item}
                        dirty={savedByKey.get(item.key)?.value !== item.value}
                        onChange={updateItem}
                        onReset={() => handleResetOne(item.key)}
                      />
                    ))}
                  </div>
                </section>
              );
            })}

            <section className="panel p-5">
              <h2 className="label-mono">Appearance</h2>
              <div className="mt-4 flex items-center gap-3">
                <span className="text-sm">Theme</span>
                <div className="inline-flex rounded-lg border border-border p-0.5">
                  {(["light", "dark"] as const).map((option) => (
                    <button
                      key={option}
                      type="button"
                      onClick={() => setTheme(option)}
                      aria-pressed={theme === option}
                      className={cn(
                        "rounded-md px-3 py-1 text-sm capitalize transition-colors",
                        theme === option
                          ? "bg-primary text-primary-foreground"
                          : "text-muted-foreground hover:text-foreground",
                      )}
                    >
                      {option}
                    </button>
                  ))}
                </div>
              </div>
            </section>

            {advanced && (
              <section className="panel p-5">
                <h2 className="label-mono">Advanced</h2>
                <div className="mt-4 space-y-1">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-sm">Database URL</span>
                    <span className="label-mono">restart required</span>
                  </div>
                  <Input value={advanced.value} readOnly className="font-mono text-xs" />
                </div>
              </section>
            )}

            <p className="px-1 pt-1 text-xs text-muted-foreground">
              SwiftGrab v0.1.0 · FastAPI + SQLite + React 19
            </p>
          </>
        )}
      </div>
    </AppShell>
  );
}

function SettingsField({
  item,
  dirty,
  onChange,
  onReset,
}: {
  item: ConfigItem;
  dirty: boolean;
  onChange: (key: string, value: string) => void;
  onReset: () => void;
}) {
  const isNumber = item.type === "int";
  const modified = item.value !== item.default;
  const step = item.step ?? 1;
  const min = item.min ?? 0;
  const hint = HINTS[item.key];

  const bump = (delta: number) => {
    const current = parseInt(item.value, 10);
    const base = Number.isNaN(current) ? min : current;
    const next = Math.max(min, base + delta * step);
    onChange(item.key, String(next));
  };

  return (
    <div className={cn("space-y-1", !isNumber && "sm:col-span-2")}>
      <div className="flex items-center gap-2">
        {dirty && <span aria-label="Modified" className="h-1.5 w-1.5 rounded-full bg-warning" />}
        <label htmlFor={`config-${item.key}`} className="text-sm">
          {item.label}
        </label>
      </div>
      <div className="flex items-center gap-2">
        {isNumber ? (
          <>
            <Button
              type="button"
              variant="outline"
              size="icon"
              aria-label={`Decrease ${item.label}`}
              onClick={() => bump(-1)}
              disabled={parseInt(item.value, 10) <= min}
            >
              <Minus className="h-4 w-4" />
            </Button>
            <Input
              id={`config-${item.key}`}
              name={`config-${item.key}`}
              type="number"
              inputMode="numeric"
              value={item.value}
              min={min}
              onChange={(e) => onChange(item.key, e.target.value)}
              className="min-w-0 flex-1 font-mono"
            />
            <Button
              type="button"
              variant="outline"
              size="icon"
              aria-label={`Increase ${item.label}`}
              onClick={() => bump(1)}
            >
              <Plus className="h-4 w-4" />
            </Button>
          </>
        ) : (
          <>
            <Input
              id={`config-${item.key}`}
              name={`config-${item.key}`}
              value={item.value}
              onChange={(e) => onChange(item.key, e.target.value)}
              className="min-w-0 flex-1 font-mono text-xs"
            />
          </>
        )}
        {modified && (
          <Button
            type="button"
            variant="outline"
            size="icon"
            aria-label={`Reset ${item.label} to default`}
            title="Reset to default"
            onClick={onReset}
          >
            <RotateCcw className="h-4 w-4" />
          </Button>
        )}
      </div>
      {hint && <p className="text-xs text-muted-foreground">{hint}</p>}
    </div>
  );
}

export default SettingsPage;
