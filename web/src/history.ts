/**
 * The decisions this browser made. The public demo lists only these, so no visitor sees
 * another's facts. Kept in localStorage, which stays on this device.
 */
const KEY = "wagecheck.decisions";
const KEEP = 200; // the most the API lists at once

export function ownDecisions(): string[] {
  try {
    const saved: unknown = JSON.parse(localStorage.getItem(KEY) ?? "[]");
    return Array.isArray(saved) ? saved.filter((id): id is string => typeof id === "string") : [];
  } catch {
    return []; // storage blocked or damaged: an empty history is the safe answer
  }
}

export function rememberDecision(id: string): void {
  try {
    localStorage.setItem(KEY, JSON.stringify([id, ...ownDecisions()].slice(0, KEEP)));
  } catch {
    // Private browsing can refuse storage. The check itself still worked.
  }
}
