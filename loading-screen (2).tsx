"use client";

import { useEffect, useState } from "react";

/**
 * Add your own images to public/loading/ to match these paths (the skater
 * action shots from your mockup). Missing images just fall back to the
 * plain ink background gradient -- nothing breaks if they're not there yet.
 */
const SPLASH_SCREENS = [
  { tagline: "The race waits for no one.", image: "/loading/skater-1.jpg" },
  { tagline: "El asfalto no perdona errores.", image: "/loading/skater-2.jpg" },
  { tagline: "Speed is nothing without control.", image: "/loading/skater-3.jpg" },
  { tagline: "La mente decide, las piernas ejecutan.", image: "/loading/skater-4.jpg" },
  { tagline: "Tactics win where strength fails.", image: "/loading/skater-5.jpg" },
];

export function LoadingScreen() {
  // Start on a stable, fixed screen so server-rendered and first-client-paint
  // HTML match exactly (Math.random() at render time would cause a
  // hydration mismatch); swap to a random one right after mount instead.
  const [screen, setScreen] = useState(SPLASH_SCREENS[0]);

  useEffect(() => {
    setScreen(SPLASH_SCREENS[Math.floor(Math.random() * SPLASH_SCREENS.length)]);
  }, []);

  return (
    <div className="relative flex min-h-screen flex-col items-center justify-center overflow-hidden bg-ink px-6">
      <div
        className="absolute inset-0 bg-cover bg-center opacity-40"
        style={{
          backgroundImage: `linear-gradient(180deg, rgba(10,11,31,0.5), rgba(10,11,31,0.97)), url(${screen.image})`,
        }}
      />
      <div className="relative z-10 flex flex-col items-center text-center">
        <p className="font-display text-4xl font-bold tracking-wide text-paper">
          i<span className="glow-text text-orange">M</span>
        </p>
        <p className="mt-1 text-xs font-medium uppercase tracking-[0.3em] text-mist">Inline Manager</p>
        <p className="mt-6 max-w-xs text-sm italic text-mist">{screen.tagline}</p>
        <div className="mt-8 flex gap-1.5">
          <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-orange" />
          <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-orange [animation-delay:150ms]" />
          <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-orange [animation-delay:300ms]" />
        </div>
      </div>
    </div>
  );
}
