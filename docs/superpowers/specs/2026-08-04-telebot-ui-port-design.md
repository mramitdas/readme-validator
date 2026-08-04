# SwiftGrab UI Port — Telebot "Ops Console" Design

Date: 2026-08-04
Status: Approved

## Goal

Replace SwiftGrab's current single-page dashboard UI with telebot's
"ops console" design system: macOS-style window frame, sidebar app shell,
collapsible active-tasks rail, oklch design tokens, JetBrains Mono accents,
and framer-motion animations. SwiftGrab remains a TanStack Start app — no
framework migration. All data comes from existing downloader/crawler API
endpoints; Tasks reuses queue data; Settings is frontend-only.

## Non-Goals

- No backend changes (no new endpoints, no settings API).
- No auth (telebot's next-auth/session has no SwiftGrab equivalent; footer
  shows static status text instead).
- No light/dark auto-switching beyond a localStorage theme toggle in Settings.
- No changes to downloader/crawler API behavior.

## Architecture

New files under `frontend/src`:

| File | Purpose |
|---|---|
| `lib/motion.ts` | Port of telebot `fadeUp`, `fadeIn`, `staggerContainer`, `spring` variants |
| `hooks/use-count-up.ts` | Port of telebot count-up hook |
| `components/layout/WindowFrame.tsx` | Traffic lights, gradient outer bg, title bar |
| `components/layout/AppShell.tsx` | Sidebar nav, sticky header, footer, mobile drawer, active-tasks rail |
| `components/layout/MobileNav.tsx` | Slide-in drawer with focus trap |
| `components/layout/Footer.tsx` | Status bar |
| `components/layout/ActiveTasksRail.tsx` | Collapsible right rail fed by real queue data |
| `routes/_shell.tsx` | Layout route wrapping the 5 pages in the shell |
| `routes/index.tsx` | Dashboard (stats, quick actions, activity) |
| `routes/downloads.tsx` | Add/bulk/crawler cards + download queue |
| `routes/crawler.tsx` | Crawler card + job status + recent crawls |
| `routes/tasks.tsx` | Queue-derived task list with search/filter/sort |
| `routes/settings.tsx` | Connection info, theme toggle, about |

Restructured existing components: `Header`/`StatPill` fold into Dashboard;
`AddDownloadCard`/`BulkAddCard`/`CrawlerCard`/`ConnectionBanner`/
`DownloadList`/`DownloadRow` restyled to `panel`/`label-mono` conventions.

## Design Tokens

Translate telebot `globals.css` + `tailwind.config.ts` into Tailwind v4
`@theme inline` in `styles.css`. Add:

- Colors: `--primary-soft`, `--subtle-foreground`, `--border-strong`,
  `--elevated`, `--info`, `--success`, `--warning` (dark-first, matching
  current SwiftGrab palette).
- Fonts: JetBrains Mono as `font-mono` (already wired via `--font-mono` if
  present; otherwise import in styles).
- Utilities: `.panel` (rounded-xl border bg-card), `.label-mono`
  (mono 11px uppercase tracking text-subtle-foreground).

## Routing

TanStack Router. `routes/_shell.tsx` renders the shell layout with
`<Outlet />`; child routes: `/` (index/dashboard), `/downloads`, `/crawler`,
`/tasks`, `/settings`. Sidebar highlights active item via layoutId pill.

## Dependency

Add `framer-motion` (single new dep) for fade-up/stagger/count-up and
animated sidebar/rail. Must be compatible with React 19.

## Key Details

- WindowFrame: traffic lights + gradient outer background tinted by hue
  per route; title bar shows current section.
- AppShell: 220px sidebar with brand ("swiftgrab" + "ops console"), nav
  (Dashboard/Downloads/Crawler/Tasks/Settings), keyboard shortcuts 1–5,
  skip-to-content link, sticky header (title + subtitle + actions),
  mobile hamburger, footer.
- ActiveTasksRail: collapsed 44px / expanded 300px, shows `active` + `queued`
  downloads from `/api/v1/downloader/queue` polled every 2s. Task cards with
  icon, mono title, target URL, status pill, progress bar + mono %. Hidden
  below `md`.
- Tasks page: reads same queue data; search box, asc/desc toggle, sort by
  date/progress, status filter pills (all/active/queued/completed/failed).
- Settings page: API base URL display (from `VITE_API_BASE_URL`),
  dark/light toggle persisted to localStorage, about block.
- Connection banner kept (shows when queue fetch fails).

## Risks

- Tailwind v4 vs v3: tokens translated manually into `@theme inline`
  (no tailwind.config.ts).
- framer-motion + React 19: pin compatible version.
- Layout must keep `h-[calc(100vh-*) ]` window-frame sizing; content area
  scrolls independently.
