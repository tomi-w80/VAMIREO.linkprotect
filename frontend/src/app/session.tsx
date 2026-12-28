import { createContext, useContext } from "react";
import type { AuthState } from "./client";

export type Session = AuthState & {
  can: (permission?: string) => boolean;
  update: (next: AuthState) => void;
  logout: () => Promise<void>;
};
export const SessionContext = createContext<Session | null>(null);

export function useSession(): Session {
  const session = useContext(SessionContext);
  if (!session) throw new Error("Sitzung fehlt");
  return session;
}
