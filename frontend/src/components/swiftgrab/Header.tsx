import { Download } from "lucide-react";
import { StatPill } from "./StatPill";

interface HeaderProps {
  active: number;
  queued: number;
  completed: number;
  failed: number;
}

export function Header({ active, queued, completed, failed }: HeaderProps) {
  return (
    <header className="flex flex-col gap-4 border-b border-border pb-6 sm:flex-row sm:items-center sm:justify-between">
      <div className="flex items-center gap-3">
        <span className="flex size-10 items-center justify-center rounded-xl bg-primary/15 text-primary">
          <Download className="size-5" />
        </span>
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">
            Swift<span className="text-primary">Grab</span>
          </h1>
          <p className="text-sm text-muted-foreground">High-speed video download manager</p>
        </div>
      </div>
      <div className="grid grid-cols-2 gap-2 sm:flex sm:flex-wrap">
        <StatPill label="Active" value={active} tone="primary" />
        <StatPill label="Queued" value={queued} />
        <StatPill label="Completed" value={completed} tone="success" />
        <StatPill label="Failed" value={failed} tone="danger" />
      </div>
    </header>
  );
}
