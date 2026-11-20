// Regenerates the service worker AFTER TanStack Start's prerender step.
//
// vite-plugin-pwa emits sw.js during the client build, but the SPA shell
// (_shell.html) is only written by the prerender step that runs afterwards.
// Without this second pass the shell would be missing from the precache and
// the app could not boot while offline.
import { generateSW } from "workbox-build";

const PUBLIC_DIR = ".output/public";

await generateSW({
  globDirectory: PUBLIC_DIR,
  globPatterns: ["**/*.{js,css,html,svg,png,ico,woff2}"],
  globIgnores: ["**/node_modules/**/*", "sw.js", "workbox-*.js"],
  swDest: `${PUBLIC_DIR}/sw.js`,
  navigateFallback: "/_shell.html",
  cleanupOutdatedCaches: true,
  // Take over open tabs immediately so the API runtime cache starts working
  // without requiring a reload after the first install.
  skipWaiting: true,
  clientsClaim: true,
  runtimeCaching: [
    {
      urlPattern: /\/api\/v1\/(downloader|config|crawler)\/.*/i,
      handler: "NetworkFirst",
      options: {
        cacheName: "swiftgrab-api",
        expiration: { maxEntries: 100, maxAgeSeconds: 60 * 60 * 24 * 7 },
        networkTimeoutSeconds: 5,
      },
    },
  ],
});

console.log("[sw] service worker regenerated with SPA shell precached");
