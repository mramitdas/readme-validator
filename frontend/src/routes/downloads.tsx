import { createFileRoute } from "@tanstack/react-router";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { AppShell } from "@/components/layout/AppShell";
import { useQueue } from "@/hooks/use-queue";
import { addBulkDownloads, addDownload, isValidHttpUrl, getApiBaseUrl } from "@/lib/api";
import { ConnectionBanner } from "@/components/swiftgrab/ConnectionBanner";
import { QueueOverview } from "@/components/swiftgrab/QueueOverview";
import { IntakeStation } from "@/components/swiftgrab/IntakeStation";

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
    <AppShell title="Downloads" subtitle="Queue videos for download">
      {queue.isError ? (
        <div className="mb-4">
          <ConnectionBanner baseUrl={getApiBaseUrl()} />
        </div>
      ) : null}
      <div className="mx-auto flex w-full max-w-[860px] flex-col gap-6">
        <QueueOverview queue={queue.data} />
        <IntakeStation
          isAddPending={addMutation.isPending}
          isBulkPending={bulkMutation.isPending}
          onAdd={handleAdd}
          onAddAll={handleBulk}
        />
      </div>
    </AppShell>
  );
}
