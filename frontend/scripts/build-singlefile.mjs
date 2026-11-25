// Bundles the built SPA (frontend/.output/public) into a single self-contained
// HTML file at docs/swiftgrab-app.html. Run after `npm run build`.
// Usage: node scripts/build-singlefile.mjs
import { rollup } from "rollup";
import { readFileSync, writeFileSync, existsSync } from "node:fs";
import { resolve, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { spawnSync } from "node:child_process";

const here = dirname(fileURLToPath(import.meta.url));
const feRoot = resolve(here, "..");
const pub = resolve(here, "../.output/public");
const shellPath = resolve(pub, "_shell.html");
const outPath = resolve(here, "../../docs/swiftgrab-app.html");

// Rebuild with in-memory routing (see src/router.tsx) so the single file works
// without a server URL. Leaves .output/public in single-file mode; a plain
// `npm run build` restores the normal PWA build.
console.log("Building with VITE_MEMORY_HISTORY=1 …");
spawnSync("npm", ["run", "build"], {
  cwd: feRoot,
  stdio: "inherit",
  env: { ...process.env, VITE_MEMORY_HISTORY: "1" },
});

if (!existsSync(shellPath)) {
  console.error("Missing .output/public/_shell.html — run `npm run build` first.");
  process.exit(1);
}

const shell = readFileSync(shellPath, "utf8");
const entry = shell.match(/src="(\/assets\/[^"]+\.js)"/)?.[1];
if (!entry) {
  console.error("Could not find entry script in _shell.html");
  process.exit(1);
}

// Re-bundle the built ESM chunks into a single file (inlines dynamic imports).
const bundle = await rollup({
  input: resolve(pub, "." + entry),
  onwarn: (w) => {
    if (w.code !== "CIRCULAR_DEPENDENCY") console.warn(w.message);
  },
});
const { output } = await bundle.generate({ format: "esm", inlineDynamicImports: true });
const js = output[0].code;
await bundle.close();

const cssPath = shell.match(/href="(\/assets\/[^"]+\.css)"/)?.[1];
const css = cssPath ? readFileSync(resolve(pub, "." + cssPath), "utf8") : "";

// Mock API responses so the file works standalone (file:// only).
const mock = {
  queue: {
    queued: [
      { id: "q1", url: "https://cdn.example.com/keynote.m3u8", title: "Keynote Highlights 2026", status: "queued" },
      { id: "q2", url: "https://cdn.example.com/hls.m3u8", title: "Tutorial — HLS Deep Dive", status: "queued" },
    ],
    active: [
      { id: "a1", url: "https://cdn.example.com/lec04.m3u8", title: "Lecture 04 — Streaming Basics", status: "downloading", progress: 46, bytes_downloaded: 51539607552, total_bytes: 117440512, speed: 5.2, eta: "2m 10s", phase: "downloading" },
    ],
    completed: [
      { id: "c1", url: "https://cdn.example.com/ep12.m3u8", title: "Episode 12 — Final Cut", status: "completed", progress: 100, total_bytes: 398458880 },
      { id: "c2", url: "https://cdn.example.com/interview.m3u8", title: "Interview — Backend Design", status: "completed", progress: 100, total_bytes: 251658240 },
      { id: "c3", url: "https://cdn.example.com/reel.m3u8", title: "Demo Reel (1080p)", status: "completed", progress: 100, total_bytes: 99614720 },
    ],
    failed: [
      { id: "f1", url: "https://cdn.example.com/live.m3u8", title: "Live Stream Recording", status: "failed", progress: 12, error: "Segment fetch timed out after 30s" },
    ],
    stopped: [],
    active_limit: 3,
  },
  settings: [
    ["DOWNLOAD_DIR", "/Users/amit/Downloads", "str", "storage", "Download directory"],
    ["ACTIVE_DOWNLOAD_LIMIT", "3", "int", "performance", "Active download limit"],
    ["PARALLEL_SEGMENTS", "6", "int", "performance", "Parallel segments"],
    ["MAX_CONCURRENT_CONNECTIONS", "24", "int", "performance", "Max concurrent connections"],
    ["REQUEST_TIMEOUT", "30", "int", "network", "Request timeout"],
    ["USER_AGENT", "SwiftGrab/1.0", "str", "network", "User agent"],
    ["CRAWLER_MAX_PAGES", "40", "int", "crawler", "Crawler max pages"],
    ["CRAWLER_MAX_URLS", "200", "int", "crawler", "Crawler max urls"],
    ["DATABASE_URL", "sqlite+aiosqlite:////Users/amit/swiftgrab.db", "str", "advanced", "Database URL"],
  ].map(([key, value, type, group, label]) => ({
    key, value, default: value, type, group, label,
    min: type === "int" ? 1 : null, max: null, step: null, unit: null,
    requires_restart: false,
  })),
};

const shim = `<script>
if (location.protocol === "file:") {
  const MOCK = ${JSON.stringify(mock)};
  const job = { job_id: "demo", status: "completed", message: "Found 4 video URLs", urls_found: 4, pages_crawled: 12, url: "" };
  const ok = (body) => new Response(JSON.stringify(body), { status: 200, headers: { "Content-Type": "application/json" } });
  window.fetch = async (input, init) => {
    const url = typeof input === "string" ? input : input.url;
    const path = url.replace(/^https?:\\/\\/[^/]+/, "");
    const respond = () => {
      if (path.endsWith("/downloader/queue")) return ok(MOCK.queue);
      if (path.endsWith("/downloader/add") || path.endsWith("/downloader/add-bulk")) {
        const body = JSON.parse(init?.body || "{}");
        const urls = body.urls || (body.url ? [body.url] : []);
        urls.forEach((u, i) => MOCK.queue.queued.push({ id: "n" + Date.now() + i, url: u, title: u.split("/").pop() || u, status: "queued" }));
        return ok({ message: "Added " + urls.length + " download(s)", added_count: urls.length });
      }
      let m = path.match(/\\/downloader\\/([^/]+)\\/(pause|resume|stop)$/);
      if (m) { const it = [...MOCK.queue.active, ...MOCK.queue.queued].find((x) => x.id === m[1]); if (it) it.status = m[2] === "pause" ? "paused" : m[2] === "resume" ? "downloading" : "stopped"; return ok(it || {}); }
      if (path.endsWith("/crawler/milfnut/url")) { const b = JSON.parse(init?.body || "{}"); job.url = b.url || ""; return ok({ job_id: job.job_id, message: "Crawl started" }); }
      m = path.match(/\\/crawler\\/([^/?]+)$/);
      if (m && !path.includes("milfnut")) return ok(job);
      if (path.endsWith("/config") && (!init?.method || init.method === "GET")) return ok({ settings: MOCK.settings });
      if (path.includes("/config/dirs")) {
        const current = "/Users/amit";
        return ok({ path: current, parent: "/Users", dirs: [current + "/Documents", current + "/Downloads", current + "/Movies"] });
      }
      m = path.match(/\\/config\\/([^/]+)$/);
      if (m && init?.method) { const it = MOCK.settings.find((s) => s.key === m[1]); if (init.method === "DELETE" && it) it.value = it.default; else if (it) it.value = JSON.parse(init.body || "{}").value; return ok({ settings: MOCK.settings }); }
      return ok({});
    };
    await new Promise((r) => setTimeout(r, 250));
    return respond();
  };
}
</script>`;

// Neutralize HTML-sensitive sequences so the inline script parses intact
// (they still evaluate to the same strings at runtime).
const jsEscaped = js.replace(/<!--/g, "<\\!--").replace(/<\/script/gi, "<\\/script");

const html = shell
  .replace(/<script src="\/registerSW\.js"><\/script>/, "")
  .replace(/<link rel="manifest"[^>]*>/, "")
  .replace(/<link rel="apple-touch-icon"[^>]*>/, "")
  .replace(/<link rel="modulepreload"[^>]*>/g, "")
  .replace(/<link rel="stylesheet" href="\/assets\/[^"]+\.css"[^>]*>/, `<style>${css}</style>`)
  .replace(/<script type="module" async="" src="\/assets\/[^"]+\.js"><\/script>/, "")
  .replace(/<link rel="modulepreload"[^>]*>\s*/g, "")
  // Use function replacements so `$` sequences in the injected content are
  // not interpreted as replacement patterns.
  .replace(/<\/body>/, () => `${shim}\n<script type="module">\n${jsEscaped}\n</script>\n</body>`);

writeFileSync(outPath, html);
console.log(`Wrote ${outPath} (${(html.length / 1024 / 1024).toFixed(2)} MB)`);
