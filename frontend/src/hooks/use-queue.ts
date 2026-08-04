import { useQuery } from "@tanstack/react-query";
import { fetchQueue } from "@/lib/api";

export function useQueue() {
  return useQuery({
    queryKey: ["queue"],
    queryFn: fetchQueue,
    refetchInterval: 2000,
    retry: false,
  });
}

export function useActiveDownloads() {
  const { data } = useQueue();
  const queued = data?.queued ?? [];
  const active = data?.active ?? [];
  return {
    items: [...active, ...queued],
    activeCount: active.length,
    queuedCount: queued.length,
    total: active.length + queued.length,
  };
}
