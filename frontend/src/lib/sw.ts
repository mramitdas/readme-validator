import { precache, registerBackgroundSync } from '@tanstack/sync'

// Cache app shell (HTML, CSS, JS)
precache(
  // The main app shell
  '/',
  '/index.html',
  '/src/start.ts',
  '/src/styles.css',
  '/manifest.json'
)

// Register background sync for download completions
registerBackgroundSync('swiftgrab-download-completed')
