import { createFileRoute } from "@tanstack/react-router";
import { AppShell } from "@/components/layout/AppShell";

export const Route = createFileRoute("/settings")({
  component: SettingsPage,
});

function SettingsPage() {
  return (
    <AppShell title="Settings" subtitle="Configure your SwiftGrab instance">
      <p className="text-sm text-muted-foreground">Settings page — coming soon.</p>
    </AppShell>
  );
}
