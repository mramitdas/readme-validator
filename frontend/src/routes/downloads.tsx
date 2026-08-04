import { createFileRoute } from "@tanstack/react-router";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { AppShell } from "@/components/layout/AppShell";
import { useQueue } from "@/hooks/use-queue";
import { addBulkDownloads, addDownload, isValidHttpUrl, API_BASE_URL } from "@/lib/api";
import { AddDownloadCard } from "@/components/swiftgrab/AddDownloadCard";
import { BulkAddCard } from "@/components/swiftgrab/BulkAddCard";
import { DownloadList } from "@/components/swiftgrab/DownloadList";
import { ConnectionBanner } from "@/components/swiftgrab/ConnectionBanner";

export const Route = createFileRoute("/downloads")({ component: DownloadsPage });

function DownloadsPage() {
  const queryClient = useQueryClient();
  const queue = useQueue();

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

  return (
    <AppShell title="Downloads" subtitle="Queue and monitor video downloads">
      {queue.isError ? (
        <div className="mb-4">
          <ConnectionBanner baseUrl={API_BASE_URL} />
        </div>
      ) : null}
      <div className="grid gap-4 lg:grid-cols-2">
        <AddDownloadCard onAdd={handleAdd} isPending={addMutation.isPending} />
        <BulkAddCard onAddAll={handleBulk} isPending={bulkMutation.isPending} />
      </div>
      <div className="mt-6">
        <DownloadList queue={queue.data} />
      </div>
    </AppShell>
  );
}
