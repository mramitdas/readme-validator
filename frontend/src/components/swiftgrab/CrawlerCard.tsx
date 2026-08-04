import { useState } from "react";
import { Radar } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import type { CrawlerJob } from "@/lib/api";

interface CrawlerCardProps {
  onStart: (input: { url: string; max_pages?: number; max_urls?: number }) => void;
  isPending: boolean;
  job?: CrawlerJob | null | undefined;
  jobId?: string | null | undefined;
}

const statusTone: Record<string, string> = {
  pending: "text-warning",
  running: "text-primary",
  completed: "text-success",
  failed: "text-destructive",
};

export function CrawlerCard({ onStart, isPending, job, jobId }: CrawlerCardProps) {
  const [url, setUrl] = useState("");
  const [maxPages, setMaxPages] = useState("");
  const [maxUrls, setMaxUrls] = useState("");

  const submit = () => {
    if (!url.trim()) return;
    const pages = Number(maxPages);
    const urls = Number(maxUrls);
    onStart({
      url: url.trim(),
      ...(maxPages && pages > 0 ? { max_pages: pages } : {}),
      ...(maxUrls && urls > 0 ? { max_urls: urls } : {}),
    });
  };

  const status = (job?.status ?? (jobId ? "pending" : "")).toLowerCase();

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">Crawler</CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        <Input
          name="crawl-url"
          value={url}
          onChange={(event) => setUrl(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter") submit();
          }}
          placeholder="https://example.com/?s=search-term"
          aria-label="Search page URL"
          maxLength={2048}
        />
        <div className="grid grid-cols-2 gap-3">
          <div className="space-y-1.5">
            <Label htmlFor="max-pages" className="text-xs text-muted-foreground">
              Max pages
            </Label>
            <Input
              id="max-pages"
              type="number"
              min={1}
              max={1000}
              value={maxPages}
              onChange={(event) => setMaxPages(event.target.value)}
              placeholder="10"
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="max-urls" className="text-xs text-muted-foreground">
              Max URLs
            </Label>
            <Input
              id="max-urls"
              type="number"
              min={1}
              max={10000}
              value={maxUrls}
              onChange={(event) => setMaxUrls(event.target.value)}
              placeholder="100"
            />
          </div>
        </div>
        <Button onClick={submit} disabled={isPending || !url.trim()} className="w-full">
          <Radar className="size-4" />
          Start crawl
        </Button>

        {jobId ? (
          <div className="rounded-lg border border-border bg-surface px-3 py-2 text-xs">
            <div className="flex items-center justify-between gap-2">
              <span className="truncate font-mono text-muted-foreground">{jobId}</span>
              <span className={`font-medium capitalize ${statusTone[status] ?? "text-foreground"}`}>
                {status || "pending"}
              </span>
            </div>
            {typeof job?.urls_found === "number" ? (
              <p className="mt-1 text-muted-foreground">{job.urls_found} URLs found</p>
            ) : null}
            {job?.error ? <p className="mt-1 text-destructive">{job.error}</p> : null}
          </div>
        ) : null}
      </CardContent>
    </Card>
  );
}
