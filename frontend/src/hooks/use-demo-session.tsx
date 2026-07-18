"use client";

import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { useQuery } from "@tanstack/react-query";

import { fetchDemoSessionOptions } from "@/lib/api";
import { readSessionKey, writeSessionKey } from "@/lib/session-storage";
import { DemoSessionOption } from "@/lib/types";

type DemoSessionContextValue = {
  options: DemoSessionOption[];
  session: DemoSessionOption | null;
  isLoading: boolean;
  isError: boolean;
  errorMessage: string | null;
  setSession: (option: DemoSessionOption) => void;
};

const DemoSessionContext = createContext<DemoSessionContextValue | null>(null);

function sessionKey(option: DemoSessionOption) {
  return `${option.user_id}::${option.tenant_id}`;
}

export function DemoSessionProvider({ children }: { children: ReactNode }) {
  const { data: options = [], isLoading, isError, error } = useQuery({
    queryKey: ["demo-session-options"],
    queryFn: fetchDemoSessionOptions,
  });
  const [selectedKey, setSelectedKey] = useState<string | null>(null);

  useEffect(() => {
    setSelectedKey(readSessionKey());
  }, []);

  useEffect(() => {
    if (!options.length) return;
    if (selectedKey && options.some((option) => sessionKey(option) === selectedKey)) return;
    const fallback = sessionKey(options[0]);
    setSelectedKey(fallback);
    writeSessionKey(fallback);
  }, [options, selectedKey]);

  useEffect(() => {
    if (selectedKey) writeSessionKey(selectedKey);
  }, [selectedKey]);

  const session = useMemo(
    () => options.find((option) => sessionKey(option) === selectedKey) ?? null,
    [options, selectedKey],
  );

  const value: DemoSessionContextValue = {
    options,
    session,
    isLoading,
    isError,
    errorMessage: error instanceof Error ? error.message : null,
    setSession: (option) => setSelectedKey(sessionKey(option)),
  };

  return <DemoSessionContext.Provider value={value}>{children}</DemoSessionContext.Provider>;
}

export function useDemoSession() {
  const context = useContext(DemoSessionContext);
  if (!context) {
    throw new Error("useDemoSession must be used inside DemoSessionProvider");
  }
  return context;
}
