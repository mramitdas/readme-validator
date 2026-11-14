import { useEffect, useRef } from "react";
import { useQueue } from "./use-queue";

const NOTIFIED_KEY = "swiftgrab-notified-completions";

function readNotified(): Set<string> {
  try {
    return new Set(JSON.parse(localStorage.getItem(NOTIFIED_KEY) ?? "[]"));
  } catch {
    return new Set();
  }
}

function writeNotified(ids: Set<string>) {
  // Keep only the most recent ids so the list cannot grow without bound.
  const trimmed = [...ids].slice(-200);
  localStorage.setItem(NOTIFIED_KEY, JSON.stringify(trimmed));
}

function notify(title: string, body: string) {
  if (!("Notification" in window) || Notification.permission !== "granted") return;
  try {
    new Notification(title, { body, icon: "/icons/icon-192.png", tag: "swiftgrab" });
  } catch {
    /* notification APIs can throw when the page is backgrounded */
  }
}

/**
 * Fires a browser notification the first time a download reaches a terminal
 * state. The set of already-notified ids is persisted so a reload does not
 * re-notify, and so it keeps working while offline (the queue comes from the
 * service worker cache).
 */
export function useDownloadNotifications() {
  const { data } = useQueue();
  const notifiedRef = useRef<Set<string> | null>(null);

  // Chrome only grants notification permission from a user gesture, so ask on
  // the first interaction with the app rather than on mount.
  useEffect(() => {
    if (!("Notification" in window)) return;
    if (Notification.permission !== "default") return;

    const ask = () => {
      Notification.requestPermission().catch(() => {});
      window.removeEventListener("pointerdown", ask);
    };
    window.addEventListener("pointerdown", ask, { once: true });
    return () => window.removeEventListener("pointerdown", ask);
  }, []);

  useEffect(() => {
    if (!data) return;
    if (notifiedRef.current === null) {
      notifiedRef.current = readNotified();
    }

    const notified = notifiedRef.current;
    const finished = [...data.completed, ...data.failed];

    for (const item of finished) {
      if (notified.has(item.id)) continue;
      notified.add(item.id);
      const failed = item.status === "failed";
      notify(
        failed ? "Download failed" : "Download complete",
        item.title || item.url,
      );
    }

    if (notified.size) writeNotified(notified);
  }, [data]);
}
