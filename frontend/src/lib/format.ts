export function formatBytes(bytes?: number | null) {
  if (!bytes || bytes <= 0) return "0 MB";
  const mb = bytes / 1024 / 1024;
  if (mb >= 1024) return `${(mb / 1024).toFixed(2)} GB`;
  return `${mb.toFixed(1)} MB`;
}

export function formatSpeed(speed?: number | null) {
  if (!speed || speed <= 0) return "—";
  return `${speed.toFixed(1)} MB/s`;
}

export function formatProgress(progress?: number | null) {
  const value = Math.max(0, Math.min(100, progress ?? 0));
  return Math.round(value);
}

export function formatEta(eta?: string | null) {
  if (!eta || eta === "Unknown") return "—";
  return eta;
}
