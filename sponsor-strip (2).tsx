"use client";

import { useEffect, useState } from "react";
import { api, resolveImageUrl } from "@/lib/api";
import type { Sponsor } from "@/lib/types";

export function SponsorStrip() {
  const [sponsors, setSponsors] = useState<Sponsor[]>([]);

  useEffect(() => {
    api.listSponsors().then(setSponsors).catch(() => {});
  }, []);

  if (sponsors.length === 0) return null;

  return (
    <div className="border-t border-white/10 px-4 py-4">
      <p className="mb-3 text-center text-[10px] font-medium uppercase tracking-[0.2em] text-mist">Powered by</p>
      <div className="flex flex-wrap items-center justify-center gap-4">
        {sponsors.map((s) => {
          const logo = (
            // Dynamic, externally-hosted logos (served by the FastAPI
            // backend) -- plain <img> avoids needing next.config remote
            // pattern config for every possible upload origin.
            // eslint-disable-next-line @next/next/no-img-element
            <img
              src={resolveImageUrl(s.logo_url)}
              alt={s.name}
              className="h-6 w-auto opacity-70 grayscale transition-opacity hover:opacity-100 hover:grayscale-0"
            />
          );
          return s.link_url ? (
            <a key={s.id} href={s.link_url} target="_blank" rel="noopener noreferrer">
              {logo}
            </a>
          ) : (
            <span key={s.id}>{logo}</span>
          );
        })}
      </div>
    </div>
  );
}
