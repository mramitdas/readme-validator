import { AlertTriangle } from "lucide-react";

export function ConnectionBanner({ baseUrl }: { baseUrl: string }) {
  return (
    <div
      role="alert"
      className="flex items-start gap-3 rounded-xl border border-destructive/40 bg-destructive/10 px-4 py-3 text-sm text-destructive"
    >
      <AlertTriangle className="mt-0.5 size-4 shrink-0" />
      <p>
        Can't reach the SwiftGrab backend at <span className="font-mono">{baseUrl}</span>. Retrying
        automatically — check that the API is running and that VITE_API_BASE_URL is correct.
      </p>
    </div>
  );
}
