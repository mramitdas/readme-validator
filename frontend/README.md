# SwiftGrab UI

Here's a prompt you can feed into an AI for UI generation:

---

**Build a modern, dark-themed web UI for "SwiftGrab" - a high-speed video downloader application.**

## Backend API Endpoints

The UI should interact with these REST API endpoints:

### Download Management

- `POST /api/v1/downloader/add` - Add a single video URL to download queue

  - Request: `{"url": "https://milfnut.com/video-slug/"}`

  - Response: `{"message": "...", "download": {id, url, title, status, progress, bytes_downloaded, speed, phase}}`

- `POST /api/v1/downloader/add-bulk` - Add multiple video URLs to download queue

  - Request: `{"urls": ["https://...", "https://..."]}`

  - Response: `{"message": "...", "added_count": N, "downloads": [...]}`

- `GET /api/v1/downloader/queue` - Get full download queue status

  - Response: `{"queued": [...], "active": [...], "completed": [...], "failed": [...], "active_limit": 2}`

- `GET /api/v1/downloader/status/{download_id}` - Get status of a specific download

### Crawler

- `POST /api/v1/crawler/milfnut/url` - Start URL-based crawler

  - Request: `{"url": "https://milfnut.com/?s=mom", "max_pages": 10, "max_urls": 100}`

  - Response: `{"message": "...", "job_id": "...", "url": "..."}`

- `GET /api/v1/crawler/{job_id}` - Check crawler job status

## Download Item Data Structure

Each download item has:

```json

{

  "id": "uuid",

  "url": "https://...",

  "title": "Video title",

  "status": "queued | downloading | completed | failed",

  "progress": 0-100,

  "bytes_downloaded": 123456,

  "speed": 12.5,

  "phase": "queued | downloading | completed | failed",

  "file_path": "/path/to/file.mp4",

  "error": null

}

```

## UI Requirements

### Design Style

- **Dark theme** with modern minimal aesthetic (like GitHub dark / Linear.app)

- Background: `#0f1117`, Cards: `#161b22`, Borders: `#21262d`

- Accent color: Blue `#4f8cff`, Success: Green `#3fb950`, Error: Red `#f85149`

- Clean typography, rounded corners (8-12px), subtle shadows

- Responsive layout that works on desktop and mobile

### Layout Sections

1. **Header**

   - App logo "SwiftGrab" with accent color on "Grab"

   - Live stats: Active downloads, Queued, Completed, Failed counts

2. **Add Download Card**

   - Single URL input field with "Add" button

   - Enter key submits

3. **Bulk Add Card**

   - Textarea for multiple URLs (one per line)

   - "Add All" and "Clear" buttons

4. **Crawler Card**

   - URL input for search page (e.g., `https://milfnut.com/?s=mom`)

   - Optional max_pages and max_urls inputs

   - "Start Crawl" button

   - Show crawler job status (pending, running, completed, failed)

5. **Downloads List**

   - Filter tabs: All, Active, Queued, Completed, Failed

   - Each download item shows:

     - Video title (truncated with ellipsis)

     - Status badge with color coding

     - Animated progress bar

     - Progress percentage

     - Bytes downloaded (formatted: MB/GB)

     - Download speed (MB/s)

     - Error message for failed downloads

   - Auto-refresh every 2 seconds

   - Empty state message when no downloads

6. **Toast Notifications**

   - Success/error feedback when adding downloads

   - Auto-dismiss after 3 seconds

### Interactions

- Add URL → POST to `/api/v1/downloader/add` → show toast → refresh queue

- Bulk add → POST to `/api/v1/downloader/add-bulk` → show toast → refresh queue

- Start crawl → POST to `/api/v1/crawler/milfnut/url` → show toast → poll job status

- Poll `/api/v1/downloader/queue` every 2 seconds to update progress bars

- Filter tabs filter the displayed downloads client-side

---

This prompt gives the AI everything it needs to generate a complete, functional UI for the SwiftGrab downloader.

This project was built with [Lovable](https://lovable.dev).

## Build with Lovable

Continue developing this project in the [Lovable editor](https://lovable.dev/projects/bc8abd18-42be-4e10-8fdb-8774862776cb).

- **Ship faster**: describe what you want to build and Lovable handles the code.
- **Stay in sync**: every change made in Lovable is committed straight to this repository.
- **Full ownership**: this code is yours. Push to `main` on GitHub and your changes sync back into Lovable, ready for your next prompt.

## Development

Prefer working locally? You need Node.js and npm — [install with nvm](https://github.com/nvm-sh/nvm#installing-and-updating).

```sh
git clone <this-repository-url>
cd <repository-name>
npm i
npm run dev
```
