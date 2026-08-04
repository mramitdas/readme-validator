import { createFileRoute } from "@tanstack/react-router";
import { AppShell } from "@/components/layout/AppShell";

export const Route = createFileRoute("/crawler")({
  component: CrawlerPage,
});

function CrawlerPage() {
  return (
    <AppShell title="Crawler" subtitle="Discover videos across the web">
      <p className="text-sm text-muted-foreground">Crawler page — coming soon.</p>
    </AppShell>
  );
}
