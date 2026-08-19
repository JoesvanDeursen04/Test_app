"use client";

import { useEffect, useMemo, useState } from "react";
import { useParams } from "next/navigation";
import { Check, Plus, Star, X } from "lucide-react";
import { RequireAuth } from "@/components/require-auth";
import { TopBar } from "@/components/top-bar";
import { api, ApiError } from "@/lib/api";
import { formatEuro } from "@/lib/format";
import type { Skater, TournamentRaces } from "@/lib/types";

const TEAM_SIZE = 5;

function TeamSelectionContent() {
  const params = useParams<{ id: string }>();
  const tournamentId = Number(params.id);

  const [tournamentData, setTournamentData] = useState<TournamentRaces | null>(null);
  const [skaters, setSkaters] = useState<Skater[] | null>(null);
  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  const [captainId, setCaptainId] = useState<number | null>(null);
  const [genderFilter, setGenderFilter] = useState<"" | "male" | "female">("");
  const [query, setQuery] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);
  const [picking, setPicking] = useState(false);

  useEffect(() => {
    api.getTournamentRaces(tournamentId).then(setTournamentData).catch(() => {});
    api.listSkaters().then(setSkaters).catch(() => {});
    api
      .getMyTeam(tournamentId)
      .then((team) => {
        setSelectedIds(team.skaters.map((s) => s.skater.id));
        const captain = team.skaters.find((s) => s.is_captain);
        if (captain) setCaptainId(captain.skater.id);
      })
      .catch((e) => {
        if (!(e instanceof ApiError && e.status === 404)) setError("Could not load your current team.");
      });
  }, [tournamentId]);

  const skatersById = useMemo(() => new Map((skaters ?? []).map((s) => [s.id, s])), [skaters]);
  const selectedSkaters = selectedIds.map((id) => skatersById.get(id)).filter((s): s is Skater => Boolean(s));
  const totalSpent = selectedSkaters.reduce((sum, s) => sum + parseFloat(s.value_price), 0);
  const budget = tournamentData ? parseFloat(tournamentData.tournament.budget) : 1_000_000;
  const remaining = budget - totalSpent;
  const isLocked = tournamentData?.is_locked ?? false;
  const overBudget = remaining < 0;

  const visibleSkaters = (skaters ?? []).filter((s) => {
    if (selectedIds.includes(s.id)) return false;
    if (genderFilter && s.gender !== genderFilter) return false;
    if (query && !s.name.toLowerCase().includes(query.toLowerCase())) return false;
    return true;
  });

  function removeSkater(id: number) {
    if (isLocked) return;
    setSaved(false);
    setSelectedIds((prev) => prev.filter((sid) => sid !== id));
    if (captainId === id) setCaptainId(null);
  }

  function addSkater(skater: Skater) {
    if (isLocked || selectedIds.length >= TEAM_SIZE) return;
    setSaved(false);
    setSelectedIds((prev) => {
      const next = [...prev, skater.id];
      if (next.length >= TEAM_SIZE) setPicking(false);
      return next;
    });
  }

  function setCaptain(id: number) {
    if (isLocked) return;
    setSaved(false);
    setCaptainId(id);
  }

  async function handleSave() {
    if (selectedIds.length !== TEAM_SIZE) {
      setError(`Pick exactly ${TEAM_SIZE} skaters (you have ${selectedIds.length}).`);
      return;
    }
    if (captainId === null) {
      setError("Pick a captain from your 5 skaters.");
      return;
    }
    setSaving(true);
    setError(null);
    try {
      await api.selectTeam(tournamentId, selectedIds, captainId);
      setSaved(true);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not save your team.");
    } finally {
      setSaving(false);
    }
  }

  const slots: (Skater | null)[] = Array.from({ length: TEAM_SIZE }, (_, i) => selectedSkaters[i] ?? null);

  return (
    <>
      <TopBar title="Your team" back />
      <div className="space-y-6 p-4 pb-32">
        {/* Budget */}
        <section>
          <div className="flex items-baseline justify-between">
            <p className="text-xs font-medium uppercase tracking-widest text-mist">Budget remaining</p>
            <p className="text-xs text-mist">
              {selectedIds.length}/{TEAM_SIZE} picked
            </p>
          </div>
          <p
            className={`glow-text mt-1 font-mono text-3xl font-bold tabular-nums ${
              overBudget ? "text-danger" : "text-orange"
            }`}
          >
            {formatEuro(remaining)}
          </p>
          <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-white/10">
            <div
              className={`h-full rounded-full transition-all duration-300 ${overBudget ? "bg-danger" : "bg-orange"}`}
              style={{ width: `${Math.min(100, (totalSpent / budget) * 100)}%` }}
            />
          </div>
        </section>

        {isLocked && (
          <p className="rounded-lg border border-orange/30 bg-orange/10 px-3 py-2 text-sm text-orange">
            Selection is locked — showing your final team.
          </p>
        )}

        {/* Podium */}
        <section>
          <p className="mb-4 text-xs font-medium uppercase tracking-widest text-mist">Your podium</p>
          <div className="flex items-end justify-between gap-1.5">
            {slots.map((skater, i) => (
              <div key={i} className="flex flex-1 flex-col items-center">
                <div className="mb-1.5 flex h-10 flex-col items-center justify-end text-center">
                  {skater ? (
                    <>
                      <button
                        onClick={() => setCaptain(skater.id)}
                        disabled={isLocked}
                        aria-label={captainId === skater.id ? `${skater.name} is captain` : `Make ${skater.name} captain`}
                        className={captainId === skater.id ? "text-orange" : "text-white/25"}
                      >
                        <Star size={14} fill={captainId === skater.id ? "currentColor" : "none"} />
                      </button>
                      <p className="line-clamp-1 max-w-[64px] text-[10px] font-medium text-paper">{skater.name}</p>
                    </>
                  ) : (
                    <span className="text-[10px] text-white/20">Empty</span>
                  )}
                </div>
                <div
                  className={`podium-shape relative flex w-full items-end justify-center pb-2 ${
                    skater
                      ? captainId === skater.id
                        ? "glow-orange bg-orange/25"
                        : "bg-surface-2"
                      : "border border-dashed border-white/15 bg-transparent"
                  }`}
                  style={{ height: 56 }}
                >
                  {!skater && !isLocked && (
                    <button onClick={() => setPicking(true)} aria-label="Add skater" className="text-white/30 hover:text-orange">
                      <Plus size={18} />
                    </button>
                  )}
                  {skater && !isLocked && (
                    <button
                      onClick={() => removeSkater(skater.id)}
                      aria-label={`Remove ${skater.name}`}
                      className="absolute -top-1 right-0.5 text-white/40 hover:text-danger"
                    >
                      <X size={12} />
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        </section>

        {/* Picker */}
        {!isLocked && (picking || selectedIds.length === 0) && (
          <section>
            <p className="mb-2 text-xs font-medium uppercase tracking-widest text-mist">Add a skater</p>
            <div className="mb-3 flex gap-2">
              <input
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search by name"
                className="flex-1 rounded-lg border border-white/10 bg-surface px-3 py-2 text-sm text-paper placeholder:text-mist focus:border-orange focus:outline-none"
              />
              <select
                value={genderFilter}
                onChange={(e) => setGenderFilter(e.target.value as "" | "male" | "female")}
                className="rounded-lg border border-white/10 bg-surface px-2 py-2 text-sm text-paper focus:border-orange focus:outline-none"
              >
                <option value="">All</option>
                <option value="female">Women</option>
                <option value="male">Men</option>
              </select>
            </div>
            <div className="max-h-72 space-y-2 overflow-y-auto">
              {visibleSkaters.map((s) => (
                <button
                  key={s.id}
                  onClick={() => addSkater(s)}
                  disabled={selectedIds.length >= TEAM_SIZE}
                  className="flex w-full items-center justify-between rounded-lg border border-white/5 bg-surface/60 p-3 text-left transition-colors hover:border-orange/40 disabled:opacity-40"
                >
                  <div className="min-w-0">
                    <p className="truncate text-sm font-medium text-paper">{s.name}</p>
                    <p className="truncate text-xs text-mist">{s.team_name ?? "Independent"}</p>
                  </div>
                  <span className="ml-2 shrink-0 font-mono text-sm tabular-nums text-mist">
                    {formatEuro(s.value_price)}
                  </span>
                </button>
              ))}
              {visibleSkaters.length === 0 && <p className="text-sm text-mist">No skaters match.</p>}
            </div>
          </section>
        )}
      </div>

      {!isLocked && (
        <div className="fixed inset-x-0 bottom-0 z-20 mx-auto max-w-md border-t border-white/10 bg-ink/95 p-4 backdrop-blur">
          {error && <p className="mb-2 text-sm text-danger">{error}</p>}
          {saved && !error && <p className="mb-2 text-sm text-green">Team saved.</p>}
          <button
            onClick={handleSave}
            disabled={saving}
            className="glow-orange flex w-full items-center justify-center gap-2 rounded-full bg-orange py-3 font-display text-sm font-bold uppercase tracking-widest text-ink transition-opacity disabled:opacity-50"
          >
            {saving ? (
              "Saving…"
            ) : (
              <>
                <Check size={16} /> Save team
              </>
            )}
          </button>
        </div>
      )}
    </>
  );
}

export default function TeamSelectionPage() {
  return (
    <RequireAuth>
      <TeamSelectionContent />
    </RequireAuth>
  );
}
