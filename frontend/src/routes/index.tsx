import { useState } from "react";
import { createFileRoute } from "@tanstack/react-router";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";

import {
  API_BASE_URL,
  addBulkDownloads,
  addDownload,
  fetchCrawlerJob,
  fetchQueue,
  isValidHttpUrl,
  startCrawl,
} from "@/lib/api";
import { AddDownloadCard } from "@/components/swiftgrab/AddDownloadCard";
import { BulkAddCard } from "@/components/swiftgrab/BulkAddCard";
import { ConnectionBanner } from "@/components/swiftgrab/ConnectionBanner";
import { CrawlerCard } from "@/components/swiftgrab/CrawlerCard";
import { DownloadList } from "@/components/swiftgrab/DownloadList";
import { Header } from "@/components/swiftgrab/Header";

const title = "SwiftGrab — High-Speed Video Download Manager";
const description =
  "Queue single or bulk video downloads, run crawls, and watch live progress, speed, and status in one dark dashboard.";

export const Route = createFileRoute("/")({
  head: () => ({
    meta: [
      { title },
      { name: "description", content: description },
      { property: "og:title", content: title },
      { property: "og:description", content: description },
    ],
  }),
  component: Index,
});

function Index() {
  const queryClient = useQueryClient();
  const [jobId, setJobId] = useState<string | null>(null);

  const queueQuery = useQuery({
    queryKey: ["queue"],
    queryFn: fetchQueue,
    refetchInterval: 2000,
    retry: false,
  });

  const jobQuery = useQuery({
    queryKey: ["crawler", jobId],
    queryFn: () => fetchCrawlerJob(jobId as string),
    enabled: Boolean(jobId),
    retry: false,
    refetchInterval: (query) => {
      const status = query.state.data?.status?.toLowerCase();
      return status === "completed" || status === "failed" ? false : 2000;
    },
  });

  const refreshQueue = () => queryClient.invalidateQueries({ queryKey: ["queue"] });

  const addMutation = useMutation({
    mutationFn: addDownload,
    onSuccess: (data) => {
      toast.success(data?.message || "Download added to the queue");
      refreshQueue();
    },
    onError: (error: Error) => toast.error(error.message),
  });

  const bulkMutation = useMutation({
    mutationFn: addBulkDownloads,
    onSuccess: (data) => {
      toast.success(data?.message || `Added ${data?.added_count ?? 0} downloads`);
      refreshQueue();
    },
    onError: (error: Error) => toast.error(error.message),
  });

  const crawlMutation = useMutation({
    mutationFn: startCrawl,
    onSuccess: (data) => {
      toast.success(data?.message || "Crawl started");
      if (data?.job_id) setJobId(data.job_id);
      refreshQueue();
    },
    onError: (error: Error) => toast.error(error.message),
  });

  const handleAdd = (url: string) => {
    if (!isValidHttpUrl(url)) {
      toast.error("Enter a valid http(s) URL");
      return;
    }
    addMutation.mutate(url);
  };

  const handleBulk = (urls: string[]) => {
    const valid = urls.filter(isValidHttpUrl);
    if (valid.length === 0) {
      toast.error("No valid http(s) URLs found");
      return;
    }
    if (valid.length < urls.length) {
      toast.warning(`Skipped ${urls.length - valid.length} invalid URL(s)`);
    }
    bulkMutation.mutate(valid);
  };

  const handleCrawl = (input: { url: string; max_pages?: number; max_urls?: number }) => {
    if (!isValidHttpUrl(input.url)) {
      toast.error("Enter a valid http(s) URL");
      return;
    }
    crawlMutation.mutate(input);
  };

  const queue = queueQuery.data;

  return (
    <main className="mx-auto w-full max-w-5xl px-4 py-8 sm:px-6 sm:py-12">
      <Header
        active={queue?.active?.length ?? 0}
        queued={queue?.queued?.length ?? 0}
        completed={queue?.completed?.length ?? 0}
        failed={queue?.failed?.length ?? 0}
      />

      {queueQuery.isError ? (
        <div className="mt-6">
          <ConnectionBanner baseUrl={API_BASE_URL} />
        </div>
      ) : null}

      <div className="mt-6 grid gap-4 lg:grid-cols-3">
        <div className="space-y-4 lg:col-span-2">
          <AddDownloadCard onAdd={handleAdd} isPending={addMutation.isPending} />
          <BulkAddCard onAddAll={handleBulk} isPending={bulkMutation.isPending} />
        </div>
        <CrawlerCard
          onStart={handleCrawl}
          isPending={crawlMutation.isPending}
          job={jobQuery.data}
          jobId={jobId}
        />
      </div>

      <div className="mt-8">
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-muted-foreground">
          Downloads
        </h2>
        <DownloadList queue={queue} />
      </div>
    </main>
  );
}
