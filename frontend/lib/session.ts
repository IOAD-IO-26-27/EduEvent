"use client";

import type { AuthTokensDto, Role, UserDto } from "@/lib/types";

// M2 — wspólne przechowywanie sesji dla interfejsu użytkownika oraz modułów M1 i M7.
const KEY = "eduevent.session";
export interface Session extends AuthTokensDto {
  user?: UserDto;
}
export function readSession(): Session | null {
  if (typeof window === "undefined") return null;
  try {
    return JSON.parse(localStorage.getItem(KEY) ?? "null") as Session | null;
  } catch {
    return null;
  }
}
export function writeSession(session: Session): void {
  localStorage.setItem(KEY, JSON.stringify(session));
  window.dispatchEvent(new Event("eduevent:session"));
}
export function clearSession(): void {
  localStorage.removeItem(KEY);
  window.dispatchEvent(new Event("eduevent:session"));
}
export function roleOf(user?: UserDto): Role {
  return user?.role ?? "guest";
}
// To tylko wskazówka dla interfejsu; dostęp nadal sprawdza backend. Odpowiedź profilu w OpenAPI
// pomija id i rolę, ale token JWT może zawierać te dane dla wspólnej sesji M1/M2/M7.
export function userClaimsFromToken(token: string): Partial<UserDto> {
  try {
    const part = token.split(".")[1];
    if (!part) return {};
    const normalized = part
      .replace(/-/g, "+")
      .replace(/_/g, "/")
      .padEnd(Math.ceil(part.length / 4) * 4, "=");
    const claims = JSON.parse(atob(normalized)) as {
      sub?: string | number;
      id?: number | string;
      userId?: number | string;
      role?: string;
      roles?: string[];
    };
    const id = Number(claims.userId ?? claims.id ?? claims.sub);
    const role = claims.role ?? claims.roles?.[0];
    return {
      ...(Number.isFinite(id) ? { id } : {}),
      ...(role ? { role: role.toLowerCase() as Role } : {}),
    };
  } catch {
    return {};
  }
}
