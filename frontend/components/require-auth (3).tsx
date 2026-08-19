"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth-context";

export function RequireAuth({ children }: { children: React.ReactNode }) {
  const { manager, loading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!loading && !manager) router.replace("/login");
  }, [loading, manager, router]);

  if (loading || !manager) {
    return <div className="flex min-h-[50vh] items-center justify-center text-sm text-mist">Loading…</div>;
  }

  return <>{children}</>;
}
