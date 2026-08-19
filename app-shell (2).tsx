"use client";

import type { ReactNode } from "react";
import { useAuth } from "@/lib/auth-context";
import { LoadingScreen } from "./loading-screen";

/** Shows the splash screen for the brief, real window where we're checking
 * localStorage for a token and fetching /auth/me -- not on a fake timer. */
export function AppShell({ children }: { children: ReactNode }) {
  const { loading } = useAuth();
  if (loading) return <LoadingScreen />;
  return <>{children}</>;
}
