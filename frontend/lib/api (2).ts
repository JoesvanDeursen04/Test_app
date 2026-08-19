import type {
  Achievement,
  AuthToken,
  CosmeticItem,
  Gender,
  Leaderboard,
  Manager,
  ManagerCosmetic,
  Skater,
  Sponsor,
  TeamSelection,
  Tournament,
  TournamentRaces,
} from "./types";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
const TOKEN_KEY = "inline_manager_token";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string): void {
  localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken(): void {
  localStorage.removeItem(TOKEN_KEY);
}

/** Backend image fields are relative paths (e.g. "/static/uploads/…") that
 * need the API's own origin, not the frontend's -- they're served by
 * FastAPI, not Next.js. */
export function resolveImageUrl(path: string | null | undefined): string | undefined {
  if (!path) return undefined;
  if (path.startsWith("http://") || path.startsWith("https://")) return path;
  return `${API_URL}${path}`;
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers = new Headers(options.headers);
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (options.body && !(options.body instanceof URLSearchParams) && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }

  const res = await fetch(`${API_URL}${path}`, { ...options, headers });

  if (!res.ok) {
    let detail: unknown = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail ?? detail;
    } catch {
      // response wasn't JSON -- keep statusText
    }
    throw new ApiError(res.status, typeof detail === "string" ? detail : JSON.stringify(detail));
  }

  if (res.status === 204) return undefined as T;
  return res.json();
}

export const api = {
  register: (username: string, email: string, password: string) =>
    request<Manager>("/auth/register", {
      method: "POST",
      body: JSON.stringify({ username, email, password }),
    }),

  login: (username: string, password: string) => {
    const body = new URLSearchParams({ username, password });
    return request<AuthToken>("/auth/login", { method: "POST", body });
  },

  me: () => request<Manager>("/auth/me"),

  listTournaments: () => request<Tournament[]>("/tournaments"),
  getTournamentRaces: (id: number) => request<TournamentRaces>(`/tournaments/${id}/races`),
  listSkaters: (gender?: Gender) => request<Skater[]>(`/skaters${gender ? `?gender=${gender}` : ""}`),

  getMyTeam: (tournamentId: number) => request<TeamSelection>(`/team/${tournamentId}`),
  selectTeam: (tournamentId: number, skaterIds: number[], captainSkaterId: number) =>
    request<TeamSelection>("/team/select", {
      method: "POST",
      body: JSON.stringify({
        tournament_id: tournamentId,
        skater_ids: skaterIds,
        captain_skater_id: captainSkaterId,
      }),
    }),

  getLeaderboard: (tournamentId: number) => request<Leaderboard>(`/leaderboard/${tournamentId}`),

  listSponsors: () => request<Sponsor[]>("/sponsors"),
  listAchievements: () => request<Achievement[]>("/achievements"),

  listShopItems: () => request<CosmeticItem[]>("/shop/items"),
  myShopItems: () => request<ManagerCosmetic[]>("/shop/my-items"),
  purchaseItem: (itemId: number) => request<ManagerCosmetic>(`/shop/purchase/${itemId}`, { method: "POST" }),
  equipItem: (itemId: number) => request<ManagerCosmetic>(`/shop/equip/${itemId}`, { method: "POST" }),
};
