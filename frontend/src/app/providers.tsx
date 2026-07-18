"use client";

import { QueryClientProvider } from "@tanstack/react-query";
import { useState, type ReactNode } from "react";

import { DemoSessionProvider } from "@/hooks/use-demo-session";
import { createQueryClient } from "@/lib/query-client";

export function Providers({ children }: { children: ReactNode }) {
  const [queryClient] = useState(() => createQueryClient());
  return (
    <QueryClientProvider client={queryClient}>
      <DemoSessionProvider>{children}</DemoSessionProvider>
    </QueryClientProvider>
  );
}
