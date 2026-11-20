import { QueryClient } from "@tanstack/react-query";
import { createMemoryHistory, createRouter } from "@tanstack/react-router";
import { routeTree } from "./routeTree.gen";

export const getRouter = () => {
  const queryClient = new QueryClient();

  const router = createRouter({
    routeTree,
    context: { queryClient },
    scrollRestoration: true,
    defaultPreloadStaleTime: 0,
    // The single-file demo build (scripts/build-singlefile.mjs) runs without a
    // server URL to route against, so it pins routing to "/" in memory.
    ...(import.meta.env["VITE_MEMORY_HISTORY"]
      ? { history: createMemoryHistory({ initialEntries: ["/"] }) }
      : {}),
  });

  return router;
};
