// @lovable.dev/vite-tanstack-config already includes the following — do NOT add them manually
// or the app will break with duplicate plugins:
//   - TanStack devtools (dev-only, first), tanstackStart, viteReact, tailwindcss, tsConfigPaths,
//     nitro (build-only using cloudflare as a default target), VITE_* env injection, @ path alias,
//     React/TanStack dedupe, error logger plugins, and sandbox detection (port/host/strictPort).
// You can pass additional config via defineConfig({ vite: { ... }, etc... }) if needed.
import { defineConfig } from "@lovable.dev/vite-tanstack-config"
import { VitePWA } from 'vite-plugin-pwa'

export default defineConfig({
  tanstackStart: {
    // Redirect TanStack Start's bundled server entry to src/server.ts (our SSR error wrapper).
    // nitro/vite builds from this
    server: { entry: "server" },
  },
  plugins: [
    VitePWA({
      register: true,
      injectRegister: 'register',
      includeAssets: ['favicon.ico'],
      manifest: {
        name: "SwiftGrab",
        short_name: "SwiftGrab",
        description: "Self-hosted batch video downloader",
        start_url: "/",
        display: "standalone",
        background_color: "#ffffff",
        theme_color: "#000000",
        orientation: "portrait-primary",
        icons: [
          {
            src: "/icons/icon-72.png",
            sizes: "72x72",
            type: "image/png"
          },
          {
            src: "/icons/icon-96.png",
            sizes: "96x96",
            type: "image/png"
          },
          {
            src: "/icons/icon-128.png",
            sizes: "128x128",
            type: "image/png"
          },
          {
            src: "/icons/icon-144.png",
            sizes: "144x144",
            type: "image/png"
          },
          {
            src: "/icons/icon-152.png",
            sizes: "152x152",
            type: "image/png"
          },
          {
            src: "/icons/icon-192.png",
            sizes: "192x192",
            type: "image/png"
          }
        ]
      }
    })
  ]
})
