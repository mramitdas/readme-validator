import { createFileRoute } from "@tanstack/react-router";
import { AppShell } from "@/components/layout/AppShell";

export const Route = createFileRoute("/tasks")({
  component: TasksPage,
});

function TasksPage() {
  return (
    <AppShell title="Tasks" subtitle="Monitor background and crawler jobs">
      <p className="text-sm text-muted-foreground">Tasks page — coming soon.</p>
    </AppShell>
  );
}
