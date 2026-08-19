// Mirrors the backend's Pydantic schemas (app/schemas.py). Decimal fields
// come across as JSON strings (Pydantic v2's default), not numbers --
// parse with parseFloat before doing math. See lib/format.ts.

export type Gender = "male" | "female";
export type TournamentType = "single_weekend" | "series";
export type RaceStatusValue = "upcoming" | "live" | "completed" | "cancelled";
export type ResultStatusValue = "finished" | "dnf" | "dns" | "dsq";
export type CosmeticCategory = "avatar" | "theme" | "badge";

export interface Gamification {
  xp: number;
  level: number;
  xp_into_level: number;
  xp_for_level: number;
  im_balance: number;
}

export interface Manager {
  id: number;
  username: string;
  email: string;
  overall_points: string;
  is_admin: boolean;
  created_at: string;
  gamification: Gamification;
  earned_achievement_codes: string[];
}

export interface Skater {
  id: number;
  name: string;
  gender: Gender;
  team_name: string | null;
  value_price: string;
  is_active_senior: boolean;
}

export interface Race {
  id: number;
  tournament_id: number;
  name_distance: string;
  date: string;
  status: RaceStatusValue;
}

export interface Tournament {
  id: number;
  name: string;
  type: TournamentType;
  start_date: string;
  end_date: string;
  budget: string;
  image_url: string | null;
  is_active: boolean;
}

export interface TournamentRaces {
  tournament: Tournament;
  races: Race[];
  lock_time: string | null;
  is_locked: boolean;
}

export interface SelectedSkater {
  skater: Skater;
  is_captain: boolean;
  purchase_price: string;
}

export interface TeamSelection {
  manager_id: number;
  tournament_id: number;
  budget: string;
  total_spent: string;
  remaining_budget: string;
  skaters: SelectedSkater[];
}

export interface LeaderboardEntry {
  rank: number;
  manager_id: number;
  username: string;
  captain_skater_id: number | null;
  tournament_points: string;
}

export interface Leaderboard {
  tournament_id: number;
  entries: LeaderboardEntry[];
}

export interface AuthToken {
  access_token: string;
  token_type: string;
}

export interface Sponsor {
  id: number;
  name: string;
  logo_url: string;
  link_url: string | null;
  display_order: number;
}

export interface CosmeticItem {
  id: number;
  name: string;
  category: CosmeticCategory;
  image_url: string;
  price_im: number;
}

export interface ManagerCosmetic {
  id: number;
  cosmetic_item: CosmeticItem;
  is_equipped: boolean;
  acquired_at: string;
}

export interface Achievement {
  id: number;
  code: string;
  name: string;
  description: string;
  icon_url: string;
}
