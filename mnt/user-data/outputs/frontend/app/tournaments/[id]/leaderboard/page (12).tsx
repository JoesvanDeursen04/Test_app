"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { TopBar } from "@/components/top-bar";
import { api, ApiError } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { formatPoints } from "@/lib/format";
import type { Leaderboard } from "@/lib/types";

function LeaderboardContent() {
  const params = useParams<{ id: string }>();
  const tournamentId = Number(params.id);
  const { manager } = useAuth();

  const [data, setData] = useState<Leaderboard | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getLeaderboard(tournamentId)
      .then(setData)
      .catch((e) => setError(e instanceof ApiError ? e.message : "Could not load the leaderboard."));
  }, [tournamentId]);

  return (
    <>
      <TopBar title="Leaderboard" back />
      <div className="p-4">
        {error && <p className="text-sm text-danger">{error}</p>}
        {!data && !error && <p className="text-sm text-mist">Loading leaderboard…</p>}
        {data?.entries.length === 0 && <p className="text-sm text-mist">No teams have been picked yet.</p>}

        <div className="space-y-1.5">
          {data?.entries.map((entry) => {
            const isYou = manager?.id === entry.manager_id;
            return (
              <div
                key={entry.manager_id}
                className={`flex items-center justify-between rounded-xl border px-3 py-2.5 ${
                  isYou ? "border-orange/40 bg-orange/10" : "border-white/5 bg-surface/60"
                }`}
              >
                <div className="flex min-w-0 items-center gap-3">
                  <span className="w-7 shrink-0 font-mono text-sm tabular-nums text-mist">#{entry.rank}</span>
                  <span className={`truncate text-sm font-medium ${isYou ? "text-orange" : "text-paper"}`}>
                    {entry.username}
                  </span>
                  {isYou && (
                    <span className="shrink-0 rounded-full bg-orange/20 px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-orange">
                      You
                    </span>
                  )}
                </div>
                <span className="ml-2 shrink-0 font-mono text-sm font-semibold tabular-nums text-paper">
                  {formatPoints(entry.tournament_points)} pts
                </span>
              </div>
            );
          })}
        </div>
      </div>
    </>
  );
}

export default function LeaderboardPage() {
  return <LeaderboardContent />;
}
