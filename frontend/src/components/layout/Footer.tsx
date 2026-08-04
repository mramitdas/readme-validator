export function Footer() {
  return (
    <footer className="flex items-center justify-between border-t border-border px-4 py-2 text-[11px] text-subtle-foreground">
      <span>SwiftGrab v0.1.0</span>
      <span>&copy; {new Date().getFullYear()} SwiftGrab</span>
      <span className="flex items-center gap-1">
        <span className="inline-block h-1.5 w-1.5 rounded-full bg-success" />
        All systems nominal
      </span>
    </footer>
  );
}
