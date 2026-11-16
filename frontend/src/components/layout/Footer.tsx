export function Footer() {
  return (
    <footer className="flex h-9 shrink-0 items-center justify-between border-t border-border px-4 text-[11px] text-subtle-foreground">
      <span>SwiftGrab v0.1.0</span>
      <span>&copy; {new Date().getFullYear()} SwiftGrab</span>
      <span className="flex items-center gap-1.5 font-medium">
        <span className="status-beacon" />
        All systems nominal
      </span>
    </footer>
  );
}
