import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from "react";
import { api } from "./api";

export interface AlertItem {
  id: string;
  incident_id: string | null;
  location_id: string | null;
  title: string;
  kind: string;
  severity: string;
  active: boolean;
  read: boolean;
  acknowledged_at: string | null;
  details: { reason?: string; location?: string; uncertain?: boolean; delivery_failed?: boolean };
  created_at: string;
}
interface AlertState {
  items: AlertItem[];
  unreadCount: number;
  state: "loading" | "ready" | "error";
  error: string;
  sound: boolean;
  announcement: string;
  refresh: () => Promise<void>;
  toggleSound: () => void;
  action: (id: string, command: "read" | "acknowledge") => Promise<void>;
  markAllRead: () => Promise<void>;
}
const Context = createContext<AlertState | null>(null);
const SOUND_KEY = "safesight.alertSound";
function storedSound() { try { return localStorage.getItem(SOUND_KEY) === "on"; } catch { return false; } }
function beep() {
  try {
    const context = new AudioContext(), oscillator = context.createOscillator(), gain = context.createGain();
    oscillator.type = "sine";
    oscillator.frequency.value = 740;
    gain.gain.setValueAtTime(0.0001, context.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.08, context.currentTime + 0.02);
    gain.gain.exponentialRampToValueAtTime(0.0001, context.currentTime + 0.19);
    oscillator.connect(gain).connect(context.destination);
    oscillator.start(); oscillator.stop(context.currentTime + 0.2);
    oscillator.onended = () => { void context.close(); };
  } catch { /* Audio may be unavailable. */ }
}
export function AlertProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<AlertItem[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [state, setState] = useState<AlertState["state"]>("loading");
  const [error, setError] = useState("");
  const [sound, setSound] = useState(storedSound);
  const [announcement, setAnnouncement] = useState("");
  const soundRef = useRef(sound), seen = useRef<Set<string> | null>(null), pending = useRef(false);
  const refresh = useCallback(async () => {
    if (pending.current) return;
    pending.current = true;
    try {
      const [list, count] = await Promise.all([
        api<{ items: AlertItem[] }>("/alerts"),
        api<{ count: number }>("/alerts/unread-count"),
      ]);
      const criticalIds = new Set(list.items.filter(item => item.active && item.severity === "critical" && !item.acknowledged_at).map(item => item.id));
      if (seen.current) {
        const fresh = [...criticalIds].filter(id => !seen.current?.has(id));
        if (fresh.length) {
          setAnnouncement(`${fresh.length} new critical alert${fresh.length === 1 ? "" : "s"}`);
          if (soundRef.current) beep();
        }
      }
      seen.current = new Set([...(seen.current || []), ...criticalIds]);
      setItems(list.items);
      setUnreadCount(count.count);
      setState("ready"); setError("");
    } catch (failure) { setError((failure as Error).message); setState("error"); }
    finally { pending.current = false; }
  }, []);
  useEffect(() => {
    const poll = () => { if (!document.hidden) void refresh(); };
    poll();
    const timer = window.setInterval(poll, 5000);
    return () => window.clearInterval(timer);
  }, [refresh]);
  function toggleSound() {
    const next = !sound;
    soundRef.current = next; setSound(next);
    try { localStorage.setItem(SOUND_KEY, next ? "on" : "off"); } catch { /* Storage may be disabled. */ }
    if (next) beep();
  }
  async function action(id: string, command: "read" | "acknowledge") {
    try { await api(`/alerts/${id}/${command}`, { method: "POST" }); await refresh(); }
    catch (failure) { setError((failure as Error).message); setState("error"); }
  }
  async function markAllRead() {
    try {
      for (const item of items.filter(item => !item.read)) await api(`/alerts/${item.id}/read`, { method: "POST" });
      await refresh();
    } catch (failure) { setError((failure as Error).message); setState("error"); }
  }
  return <Context.Provider value={{ items, unreadCount, state, error, sound, announcement, refresh, toggleSound, action, markAllRead }}>{children}</Context.Provider>;
}
export function useAlertStore() {
  const state = useContext(Context);
  if (!state) throw new Error("AlertProvider is missing");
  return state;
}
