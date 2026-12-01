"use client";
import {
  createContext,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";
import {
  clearSession,
  readSession,
  type Session,
  writeSession,
} from "@/lib/session";
import type { UserDto } from "@/lib/types";
interface AuthValue {
  session: Session | null;
  user?: UserDto;
  ready: boolean;
  set: (s: Session) => void;
  logout: () => Promise<void>;
}
const Context = createContext<AuthValue>({
  session: null,
  ready: false,
  set: () => undefined,
  logout: async () => undefined,
});
// M2 — jeden dostawca sesji udostępnia stan logowania na wszystkich stronach użytkownika.
export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session | null>(null);
  const [ready, setReady] = useState(false);
  useEffect(() => {
    const sync = () => setSession(readSession());
    sync();
    setReady(true);
    window.addEventListener("eduevent:session", sync);
    return () => window.removeEventListener("eduevent:session", sync);
  }, []);
  async function logout() {
    try {
      const { api } = await import("@/lib/api");
      await api("/auth/logout", { method: "POST" });
    } finally {
      clearSession();
      setSession(null);
    }
  }
  return (
    <Context.Provider
      value={{ session, user: session?.user, ready, set: writeSession, logout }}
    >
      {children}
    </Context.Provider>
  );
}
export const useAuth = () => useContext(Context);
