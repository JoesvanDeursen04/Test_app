"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Coins, Trophy } from "lucide-react";
import { RequireAuth } from "@/components/require-auth";
import { SponsorStrip } from "@/components/sponsor-strip";
import { TopBar } from "@/components/top-bar";
import { api, ApiError, resolveImageUrl } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { formatPoints } from "@/lib/format";
import type { Achievement, Tournament } from "@/lib/types";

function DashboardContent() {
  const { manager } = useAuth();
  const [tournaments, setTournaments] = useState<Tournament[] | null>(null);
  const [achievements, setAchievements] = useState<Achievement[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .listTournaments()
      .then(setTournaments)
      .catch((e) => setError(e instanceof ApiError ? e.message : "Could not load tournaments"));
    api.listAchievements().then(setAchievements).catch(() => {});
  }, []);

  if (!manager) return null;
  const g = manager.gamification;
  const earnedSet = new Set(manager.earned_achievement_codes);

  return (
    <>
      <TopBar />
      <div className="space-y-4 p-4">
        {/* Profile / gamification */}
        <section className="rounded-2xl border border-white/10 bg-surface p-4">
          <div className="flex items-center gap-3">
            <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-xl border-2 border-white/15 bg-surface-2 text-lg font-bold text-mist">
              {manager.username.slice(0, 2).toUpperCase()}
            </div>
            <div className="min-w-0 flex-1">
              <p className="truncate font-display text-lg font-semibold tracking-wide text-paper">
                {manager.username}
              </p>
              <p className="text-xs text-mist">ID {String(manager.id).padStart(6, "0")}</p>
            </div>
            <div className="flex shrink-0 items-center gap-1.5 rounded-full bg-surface-2 px-3 py-1.5">
              <Coins size={14} className="text-orange" />
              <span className="font-mono text-sm font-semibold tabular-nums text-paper">{g.im_balance}</span>
              <span className="text-xs text-mist">IM</span>
            </div>
          </div>

          <div className="mt-4">
            <div className="flex items-baseline justify-between text-xs">
              <span className="font-semibold uppercase tracking-widest text-orange">Level {g.level}</span>
              <span className="font-mono tabular-nums text-mist">
                {g.xp_into_level}/{g.xp_for_level} XP
              </span>
            </div>
            <div className="mt-1.5 h-1.5 w-full overflow-hidden rounded-full bg-white/10">
              <div
                className="h-full rounded-full bg-orange transition-all duration-500"
                style={{ width: `${Math.min(100, (g.xp_into_level / g.xp_for_level) * 100)}%` }}
              />
            </div>
          </div>

          {achievements.length > 0 && (
            <div className="mt-4">
              <p className="mb-2 text-xs font-medium uppercase tracking-widest text-mist">Achievements</p>
              <div className="flex flex-wrap gap-2">
                {achievements.map((a) => {
                  const earned = earnedSet.has(a.code);
                  return (
                    <div
                      key={a.id}
                      title={`${a.name} — ${a.description}`}
                      className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-full border-2 text-xs font-bold ${
                        earned ? "border-orange bg-orange/15 text-orange" : "border-white/15 text-white/20"
                      }`}
                    >
                      {a.name.slice(0, 1)}
                    </div>
                  );
                })}
              </div>
            </div>
          )}
        </section>

        {/* Season points */}
        <section className="flex items-center justify-between rounded-2xl border border-white/10 bg-surface p-4">
          <div className="flex items-center gap-2">
            <Trophy size={18} className="text-orange" />
            <span className="text-sm text-mist">Season points</span>
          </div>
          <span className="glow-text font-mono text-2xl font-bold tabular-nums text-orange">
            {formatPoints(manager.overall_points)}
          </span>
        </section>

        {/* Tournaments */}
        <section>
          <p className="mb-3 text-xs font-medium uppercase tracking-widest text-mist">Tournaments</p>
          {error && <p className="text-sm text-danger">{error}</p>}
          {!tournaments && !error && <p className="text-sm text-mist">Loading tournaments…</p>}
          {tournaments?.length === 0 && (
            <p className="text-sm text-mist">No tournaments yet — check back closer to race day.</p>
          )}
          <div className="flex gap-3 overflow-x-auto pb-1">
            {tournaments?.map((t) => (
              <Link
                key={t.id}
                href={`/tournaments/${t.id}`}
                className="block w-40 shrink-0 overflow-hidden rounded-xl border border-white/10 bg-surface transition-colors hover:border-orange/40"
              >
                <div
                  className="h-20 bg-surface-2 bg-cover bg-center"
                  style={t.image_url ? { backgroundImage: `url(${resolveImageUrl(t.image_url)})` } : undefined}
                />
                <div className="p-3">
                  <p className="truncate font-display text-sm font-semibold tracking-wide text-paper">{t.name}</p>
                  <p className="mt-0.5 text-[11px] text-mist">
                    {new Date(t.start_date).toLocaleDateString("en-GB", { day: "numeric", month: "short" })}
                  </p>
                </div>
              </Link>
            ))}
          </div>
        </section>
      </div>
      <SponsorStrip />
    </>
  );
}

export default function DashboardPage() {
  return (
    <RequireAuth>
      <DashboardContent />
    </RequireAuth>
  );
}
