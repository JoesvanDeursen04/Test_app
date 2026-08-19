"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { ChevronLeft, LogOut } from "lucide-react";
import { useAuth } from "@/lib/auth-context";

export function TopBar({ title, back }: { title?: string; back?: boolean }) {
  const router = useRouter();
  const { manager, logout } = useAuth();

  return (
    <header className="sticky top-0 z-20 flex items-center justify-between border-b border-white/10 bg-ink/95 px-4 py-3 backdrop-blur">
      <div className="flex items-center gap-3">
        {back ? (
          <button onClick={() => router.back()} aria-label="Back" className="text-paper">
            <ChevronLeft size={22} />
          </button>
        ) : (
          <Link href="/" className="flex items-center gap-2">
            <span className="font-display text-xl font-bold tracking-wide text-paper">
              i<span className="text-orange">M</span>
            </span>
          </Link>
        )}
        {title && <h1 className="truncate font-display text-base font-semibold tracking-wide text-paper">{title}</h1>}
      </div>
      {manager && !back && (
        <button onClick={logout} aria-label="Log out" className="text-mist transition-colors hover:text-paper">
          <LogOut size={18} />
        </button>
      )}
    </header>
  );
}
