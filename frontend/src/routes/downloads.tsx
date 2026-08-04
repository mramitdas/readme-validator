import { createFileRoute } from "@tanstack/react-router";
import { AppShell } from "@/components/layout/AppShell";

export const Route = createFileRoute("/downloads")({
  component: DownloadsPage,
});

function DownloadsPage() {
  return (
    <AppShell title="Downloads" subtitle="Manage your download queue">
      <p className="text-sm text-muted-foreground">Downloads page — coming soon.</p>
    </AppShell>
  );
}
