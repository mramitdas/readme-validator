import { Link, useRouterState } from "@tanstack/react-router";
import { motion } from "framer-motion";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { LayoutDashboard, Download, ListChecks, Menu, Radar, Settings } from "lucide-react";
import { cn } from "@/lib/utils";
import { fadeUp } from "@/lib/motion";
import { Footer } from "./Footer";
import { ActiveTasksRail } from "./ActiveTasksRail";
import { MobileNav, type NavItem } from "./MobileNav";

export const navItems: NavItem[] = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, exact: true },
  { to: "/downloads", label: "Downloads", icon: Download },
  { to: "/crawler", label: "Crawler", icon: Radar },
  { to: "/tasks", label: "Tasks", icon: ListChecks },
  { to: "/settings", label: "Settings", icon: Settings },
];

interface AppShellProps {
  title: ReactNode;
  subtitle?: string;
  actions?: ReactNode;
  children: ReactNode;
  /**
   * Stage layout: the content fills the area edge to edge, the header sits
   * flush without the blurred backdrop, and the active-downloads rail is
   * replaced by the page's own aside.
   */
  stage?: boolean;
}

export function AppShell({ title, subtitle, actions, children, stage = false }: AppShellProps) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const pathname = useRouterState({ select: (s) => s.location.pathname });
  const navRefs = useRef<(HTMLAnchorElement | null)[]>([]);

  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if (e.metaKey || e.ctrlKey || e.altKey) return;
      if (
        e.target instanceof HTMLInputElement ||
        e.target instanceof HTMLTextAreaElement ||
        e.target instanceof HTMLSelectElement ||
        (e.target instanceof HTMLElement && e.target.isContentEditable)
      )
        return;
      const key = parseInt(e.key);
      if (key >= 1 && key <= navItems.length) {
        e.preventDefault();
        navRefs.current[key - 1]?.click();
      }
    };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, []);

  const isActive = (item: NavItem) => {
    if (item.exact) return pathname === item.to;
    if (item.to === "/") return pathname === "/";
    return pathname === item.to || pathname.startsWith(item.to + "/");
  };

  return (
    <div className="flex h-full flex-col">
      <div className="flex flex-1 overflow-hidden">
        <a
          href="#main-content"
          className="sr-only focus-visible:not-sr-only focus-visible:absolute focus-visible:left-2 focus-visible:top-2 focus-visible:z-50 focus-visible:rounded-lg focus-visible:bg-background focus-visible:px-4 focus-visible:py-2 focus-visible:text-sm focus-visible:ring-2 focus-visible:ring-primary"
        >
          Skip to content
        </a>
        <aside
          aria-label="Sidebar"
          className="hidden w-[220px] shrink-0 flex-col border-r border-border bg-sidebar md:flex"
        >
          <div className="flex items-center gap-2.5 px-4 py-4">
            <div className="grid h-8 w-8 place-items-center rounded-lg bg-primary font-mono text-xs font-bold text-primary-foreground">
              SG
            </div>
            <div className="min-w-0">
              <p className="truncate font-mono text-sm font-bold tracking-tight">swiftgrab</p>
              <p className="label-mono">ops console</p>
            </div>
          </div>

          <nav
            aria-label="Main navigation"
            className="relative min-h-0 flex-1 space-y-0.5 overflow-y-auto px-2"
          >
            {navItems.map((item, idx) => {
              const active = isActive(item);
              return (
                <Link
                  key={item.to}
                  ref={(el) => {
                    navRefs.current[idx] = el;
                  }}
                  to={item.to as never}
                  aria-current={active ? "page" : undefined}
                  className={cn(
                    "group relative flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm transition-colors duration-200",
                    active
                      ? "font-medium"
                      : "text-muted-foreground hover:bg-muted hover:text-foreground",
                  )}
                >
                  {active && (
                    <motion.div
                      layoutId="sidebar-active"
                      className="absolute inset-0 rounded-lg bg-primary-soft"
                      transition={{ type: "spring", stiffness: 300, damping: 30 }}
                    />
                  )}
                  <span className="relative z-10 flex items-center gap-2.5">
                    <item.icon
                      className={cn("h-4 w-4", active && "text-primary")}
                      strokeWidth={1.75}
                    />
                    {item.label}
                  </span>
                </Link>
              );
            })}
          </nav>
        </aside>

        <main
          className={
            stage
              ? "flex min-w-0 flex-1 flex-col overflow-hidden"
              : "min-w-0 flex-1 overflow-y-auto"
          }
        >
          <div
            className={
              stage
                ? "flex flex-wrap items-center justify-between gap-4 border-b border-border bg-card px-6 py-4"
                : "sticky top-0 z-10 flex flex-wrap items-end justify-between gap-4 border-b border-border bg-background/80 px-6 py-5 backdrop-blur-sm"
            }
          >
            <div className="min-w-0">
              <h1 className="truncate text-xl font-semibold tracking-tight">{title}</h1>
              {subtitle && (
                <p className="mt-1 truncate text-sm text-muted-foreground">{subtitle}</p>
              )}
            </div>
            <div className="flex items-center gap-2">
              {actions}
              <button
                type="button"
                onClick={() => setMobileOpen(true)}
                className="ml-1 inline-flex h-9 w-9 items-center justify-center rounded-lg text-muted-foreground hover:bg-muted hover:text-foreground md:hidden"
                aria-label="Open navigation menu"
              >
                <Menu className="h-5 w-5" />
              </button>
            </div>
          </div>
          <div
            id="main-content"
            className={stage ? "flex min-h-0 flex-1 flex-col overflow-hidden" : "p-6"}
          >
            <motion.div
              key={pathname}
              variants={fadeUp}
              initial="hidden"
              animate="show"
              className={stage ? "flex min-h-0 flex-1 flex-col" : undefined}
            >
              {children}
            </motion.div>
          </div>
        </main>

        {!stage && <ActiveTasksRail />}
      </div>
      <MobileNav open={mobileOpen} onOpenChange={setMobileOpen} items={navItems} />
      <Footer />
    </div>
  );
}
