import { createFileRoute } from "@tanstack/react-router";
import { toast } from "sonner";
import { AppShell } from "@/components/layout/AppShell";
import { Button } from "@/components/ui/button";
import { useTheme } from "@/hooks/use-theme";
import { API_BASE_URL } from "@/lib/api";

export const Route = createFileRoute("/settings")({
  component: SettingsPage,
});

function SettingsPage() {
  const { theme, toggleTheme } = useTheme();

  const handleCheckConnection = () => {
    toast.info("Simulated: server reachable");
  };

  return (
    <AppShell title="Settings" subtitle="Manage your app">
      <div className="mx-auto max-w-2xl space-y-4">
        <section className="panel p-5">
          <h2 className="label-mono">Connection</h2>
          <p className="mt-3 font-mono text-sm text-muted-foreground">{API_BASE_URL}</p>
          <Button type="button" onClick={handleCheckConnection} className="mt-4">
            Check connection
          </Button>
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
