"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { ListOrdered, Users } from "lucide-react";
import { RequireAuth } from "@/components/require-auth";
import { TopBar } from "@/components/top-bar";
import { api, resolveImageUrl } from "@/lib/api";
import type { TournamentRaces } from "@/lib/types";

function TournamentHub() {
  const params = useParams<{ id: string }>();
  const tournamentId = Number(params.id);
  const [data, setData] = useState<TournamentRaces | null>(null);

  useEffect(() => {
    api.getTournamentRaces(tournamentId).then(setData).catch(() => setData(null));
  }, [tournamentId]);

  return (
    <>
      <TopBar title={data?.tournament.name ?? "Tournament"} back />
      {data?.tournament.image_url && (
        <div
          className="h-32 bg-surface-2 bg-cover bg-center"
          style={{ backgroundImage: `url(${resolveImageUrl(data.tournament.image_url)})` }}
        />
      )}
      <div className="space-y-4 p-4">
        {data?.is_locked && (
          <p className="rounded-lg border border-orange/30 bg-orange/10 px-3 py-2 text-sm text-orange">
            Team selection is locked for this tournament.
          </p>
        )}
        {data && !data.is_locked && data.lock_time && (
          <p className="text-sm text-mist">
            Selection closes{" "}
            {new Date(data.lock_time).toLocaleString("en-GB", {
              day: "numeric",
              month: "short",
              hour: "2-digit",
              minute: "2-digit",
            })}
          </p>
        )}

        <Link
          href={`/tournaments/${tournamentId}/team`}
          className="flex items-center justify-between rounded-xl border border-white/10 bg-surface p-4 transition-colors hover:border-orange/40"
        >
          <span className="flex items-center gap-3">
            <Users size={20} className="text-orange" />
            <span className="font-display text-base font-semibold tracking-wide text-paper">Your team</span>
          </span>
          <span className="text-mist">›</span>
        </Link>

        <Link
          href={`/tournaments/${tournamentId}/leaderboard`}
          className="flex items-center justify-between rounded-xl border border-white/10 bg-surface p-4 transition-colors hover:border-orange/40"
        >
          <span className="flex items-center gap-3">
            <ListOrdered size={20} className="text-orange" />
            <span className="font-display text-base font-semibold tracking-wide text-paper">Leaderboard</span>
          </span>
          <span className="text-mist">›</span>
        </Link>

        <section>
          <p className="mb-2 text-xs font-medium uppercase tracking-widest text-mist">Races</p>
          <div className="space-y-2">
            {data?.races.map((r) => (
              <div
                key={r.id}
                className="flex items-center justify-between rounded-lg border border-white/5 bg-surface/60 px-3 py-2 text-sm"
              >
                <span className="text-paper">{r.name_distance}</span>
                <span className="font-mono text-xs text-mist">
                  {new Date(r.date).toLocaleString("en-GB", {
                    day: "numeric",
                    month: "short",
                    hour: "2-digit",
                    minute: "2-digit",
                  })}
                </span>
              </div>
            ))}
            {data && data.races.length === 0 && <p className="text-sm text-mist">No races added yet.</p>}
          </div>
        </section>
      </div>
    </>
  );
}

export default function TournamentPage() {
  return (
    <RequireAuth>
      <TournamentHub />
    </RequireAuth>
  );
}
