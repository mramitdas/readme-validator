import { useState } from "react";
import { createFileRoute } from "@tanstack/react-router";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { motion } from "framer-motion";
import { AppShell } from "@/components/layout/AppShell";
import { CrawlerCard } from "@/components/swiftgrab/CrawlerCard";
import { ConnectionBanner } from "@/components/swiftgrab/ConnectionBanner";
import { API_BASE_URL, fetchCrawlerJob, startCrawl } from "@/lib/api";
import { useQueue } from "@/hooks/use-queue";
import { fadeUp } from "@/lib/motion";

export const Route = createFileRoute("/crawler")({ component: CrawlerPage });

function CrawlerPage() {
  const queryClient = useQueryClient();
  const queue = useQueue();
  const [jobId, setJobId] = useState<string | null>(null);

  const crawlMutation = useMutation({
    mutationFn: startCrawl,
    onSuccess: (data) => {
      toast.success(data?.message || "Crawl started");
      if (data?.job_id) setJobId(data.job_id);
      queryClient.invalidateQueries({ queryKey: ["queue"] });
    },
    onError: (error: Error) => toast.error(error.message),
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

  return (
    <AppShell title="Crawler" subtitle="Discover video URLs from a search page">
      {queue.isError || jobQuery.isError ? (
        <div className="mb-4">
          <ConnectionBanner baseUrl={API_BASE_URL} />
        </div>
      ) : null}
      <motion.div variants={fadeUp} initial="hidden" animate="show" className="mx-auto max-w-2xl">
        <CrawlerCard
          onStart={crawlMutation.mutate}
          isPending={crawlMutation.isPending}
          job={jobQuery.data}
          jobId={jobId}
        />
      </motion.div>
    </AppShell>
  );
}
