import type { ReactNode } from "react";

export function WindowFrame({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div
      className="min-h-screen w-full p-3 sm:p-6"
      style={{
        background: "linear-gradient(135deg, oklch(0.14 0.015 268) 0%, oklch(0.10 0.02 278) 100%)",
      }}
    >
      <div className="mx-auto flex min-h-[calc(100vh-1.5rem)] sm:min-h-[calc(100vh-3rem)] max-w-[1400px] flex-col overflow-hidden rounded-xl border border-border bg-background shadow-[0_25px_80px_-20px_rgba(0,0,0,0.5)]">
        <div className="relative grid h-9 shrink-0 grid-cols-[auto_1fr_auto] items-center gap-3 px-3 border-b border-border bg-card">
          <div className="flex items-center gap-2">
            <span className="h-3 w-3 rounded-full bg-[#ff5f57]" />
            <span className="h-3 w-3 rounded-full bg-[#febc2e]" />
            <span className="h-3 w-3 rounded-full bg-[#28c840]" />
          </div>
          <p className="truncate text-center text-xs font-medium text-muted-foreground">{title}</p>
          <span className="w-12" />
        </div>
        <div className="min-h-0 flex-1 overflow-hidden">{children}</div>
      </div>
    </div>
  );
}
