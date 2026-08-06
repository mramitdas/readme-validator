import { useEffect, useState } from "react";
import { createFileRoute } from "@tanstack/react-router";
import { RotateCcw, Save } from "lucide-react";
import { toast } from "sonner";
import { AppShell } from "@/components/layout/AppShell";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { cn } from "@/lib/utils";
import { useTheme } from "@/hooks/use-theme";
import {
  fetchConfig,
  getApiBaseUrl,
  resetApiBaseUrl,
  resetConfigSetting,
  setApiBaseUrl,
  updateConfig,
  type ConfigItem,
} from "@/lib/api";

export const Route = createFileRoute("/settings")({
  component: SettingsPage,
});

function SettingsPage() {
  const { theme, toggleTheme } = useTheme();
  const [apiBase, setApiBase] = useState(getApiBaseUrl());
  const [config, setConfig] = useState<ConfigItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    let cancelled = false;
    fetchConfig()
      .then((data) => {
        if (!cancelled) setConfig(data.settings ?? []);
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

  const updateItem = (key: string, value: string) => {
    setConfig((prev) => prev.map((item) => (item.key === key ? { ...item, value } : item)));
  };

  const handleSaveApiBase = () => {
    const trimmed = apiBase.trim().replace(/\/$/, "");
    if (!trimmed) {
      toast.error("API base URL cannot be empty");
      return;
    }
    setApiBaseUrl(trimmed);
    setApiBase(trimmed);
    toast.success("API base URL saved");
  };

  const handleResetApiBase = () => {
    resetApiBaseUrl();
    setApiBase(getApiBaseUrl());
    toast.success("API base URL reset");
  };

  const handleSaveConfig = async () => {
    setSaving(true);
    try {
      const updates: Record<string, string> = {};
      config.forEach((item) => {
        updates[item.key] = item.value;
      });
      const data = await updateConfig(updates);
      setConfig(data.settings ?? []);
      toast.success("Backend settings saved");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Failed to save backend settings");
    } finally {
      setSaving(false);
    }
  };

  const handleResetSetting = async (key: string) => {
    try {
      const data = await resetConfigSetting(key);
      setConfig(data.settings ?? []);
      toast.success("Setting reset to default");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Failed to reset setting");
    }
  };

  const liveItems = config.filter((item) => !item.requires_restart);
  const restartItems = config.filter((item) => item.requires_restart);

  return (
    <AppShell title="Settings" subtitle="Manage your app">
      <div className="mx-auto max-w-2xl space-y-4">
        <section className="panel p-5">
          <h2 className="label-mono">Connection</h2>
          <p className="mt-3 font-mono text-sm text-muted-foreground">{getApiBaseUrl()}</p>
          <div className="mt-3 space-y-2">
            <Label htmlFor="api-base" className="text-xs text-muted-foreground">
              Backend API base URL
            </Label>
            <div className="flex gap-2">
              <Input
                id="api-base"
                name="api-base"
                value={apiBase}
                onChange={(e) => setApiBase(e.target.value)}
                placeholder="http://localhost:8000"
              />
              <Button type="button" onClick={handleSaveApiBase}>
                Save
              </Button>
              <Button
                type="button"
                variant="outline"
                aria-label="Reset API base URL to default"
                onClick={handleResetApiBase}
              >
                <RotateCcw className="h-4 w-4" />
              </Button>
            </div>
          </div>
        </section>

        <section className="panel p-5">
          <h2 className="label-mono">Backend settings</h2>
          {loading ? (
            <p className="mt-3 text-sm text-muted-foreground">Loading…</p>
          ) : (
            <>
              <div className="mt-3 space-y-5">
                <div className="space-y-3">
                  {liveItems.length > 0 && (
                    <h3 className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
                      Applied live
                    </h3>
                  )}
                  {liveItems.map((item) => (
                    <ConfigField
                      key={item.key}
                      item={item}
                      onChange={updateItem}
                      onReset={() => handleResetSetting(item.key)}
                    />
                  ))}
                </div>
                {restartItems.length > 0 && (
                  <div className="space-y-3 rounded-lg border border-border p-3">
                    <h3 className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
                      Restart required
                    </h3>
                    {restartItems.map((item) => (
                      <ConfigField key={item.key} item={item} onChange={updateItem} readOnly />
                    ))}
                  </div>
                )}
              </div>
              <div className="mt-4">
                <Button type="button" onClick={handleSaveConfig} disabled={saving}>
                  <Save className="mr-2 h-4 w-4" />
                  {saving ? "Saving…" : "Save backend settings"}
                </Button>
              </div>
            </>
          )}
        </section>

        <section className="panel p-5">
          <h2 className="label-mono">Appearance</h2>
          <Button type="button" variant="outline" onClick={toggleTheme} className="mt-3">
            {theme === "dark" ? "Switch to light mode" : "Switch to dark mode"}
          </Button>
        </section>

        <section className="panel p-5">
          <h2 className="label-mono">About</h2>
          <p className="mt-3 text-sm">SwiftGrab v0.1.0</p>
          <p className="mt-1 text-sm text-muted-foreground">
            A download manager for grabbing video content from supported sites.
          </p>
        </section>
      </div>
    </AppShell>
  );
}

function ConfigField({
  item,
  onChange,
  onReset,
  readOnly = false,
}: {
  item: ConfigItem;
  onChange: (key: string, value: string) => void;
  onReset?: () => void;
  readOnly?: boolean;
}) {
  return (
    <div className="space-y-1">
      <Label htmlFor={`config-${item.key}`} className="text-sm">
        {item.label}
      </Label>
      <div className="flex items-center gap-2">
        <Input
          id={`config-${item.key}`}
          name={`config-${item.key}`}
          value={item.value}
          onChange={(e) => onChange(item.key, e.target.value)}
          readOnly={readOnly}
          className={cn("min-w-0 flex-1", readOnly && "opacity-70")}
        />
        {!readOnly && onReset && (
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
    </div>
  );
}

export default SettingsPage;
