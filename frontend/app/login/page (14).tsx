"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ChevronRight } from "lucide-react";
import { ApiError } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";

export default function LoginPage() {
  const { login, manager } = useAuth();
  const router = useRouter();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (manager) router.replace("/");
  }, [manager, router]);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      await login(username, password);
      router.push("/");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not log in.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="flex min-h-screen flex-col justify-center px-6 py-12">
      <div className="mx-auto w-full max-w-sm rounded-2xl border border-white/10 bg-surface/60 p-8 backdrop-blur">
        <div className="text-center">
          <p className="font-display text-3xl font-bold tracking-wide text-paper">
            i<span className="glow-text text-orange">M</span>
          </p>
          <p className="mt-1 text-sm font-medium uppercase tracking-[0.25em] text-paper">Inline Manager</p>
          <p className="mt-1 text-xs uppercase tracking-[0.2em] text-mist">Speed. Strategy. Glory.</p>
        </div>

        <form onSubmit={handleSubmit} className="mt-8 space-y-5">
          <div>
            <label htmlFor="username" className="mb-1 block text-xs font-medium uppercase tracking-widest text-mist">
              Username
            </label>
            <input
              id="username"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              required
              autoComplete="username"
              className="w-full border-b border-white/20 bg-transparent py-2 text-paper outline-none transition-colors focus:border-orange"
            />
          </div>
          <div>
            <label htmlFor="password" className="mb-1 block text-xs font-medium uppercase tracking-widest text-mist">
              Password
            </label>
            <input
              id="password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              autoComplete="current-password"
              className="w-full border-b border-white/20 bg-transparent py-2 text-paper outline-none transition-colors focus:border-orange"
            />
          </div>

          {error && <p className="text-sm text-danger">{error}</p>}

          <button
            type="submit"
            disabled={submitting}
            className="glow-orange mt-2 flex w-full items-center justify-center gap-1 rounded-full bg-orange py-3 font-display text-sm font-bold uppercase tracking-widest text-ink transition-opacity disabled:opacity-50"
          >
            {submitting ? (
              "Locking in…"
            ) : (
              <>
                Lock in <ChevronRight size={16} />
              </>
            )}
          </button>
        </form>

        <p className="mt-6 text-center text-sm text-mist">
          New manager?{" "}
          <Link href="/register" className="font-medium text-orange">
            Register
          </Link>
        </p>
      </div>
    </div>
  );
}
