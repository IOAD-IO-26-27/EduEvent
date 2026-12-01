"use client";

import { clearSession, readSession, writeSession } from "@/lib/session";
import type { ApiErrorDto, AuthTokensDto } from "@/lib/types";

// M2 — każde żądanie do backendu przechodzi przez ten klient; goście mogą działać bez tokenu.
const BASE = (
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/v1"
).replace(/\/$/, "");
let refreshing: Promise<boolean> | null = null;
function redirectToLogin() {
  if (
    typeof window !== "undefined" &&
    !window.location.pathname.startsWith("/login")
  )
    window.location.assign(
      `/login?next=${encodeURIComponent(window.location.pathname)}`,
    );
}
async function refreshSession(): Promise<boolean> {
  const session = readSession();
  if (!session?.refreshToken) return false;
  if (!refreshing)
    refreshing = fetch(`${BASE}/auth/refresh`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refreshToken: session.refreshToken }),
    })
      .then(async (r) => {
        if (!r.ok) return false;
        const tokens = (await r.json()) as AuthTokensDto;
        writeSession({ ...session, ...tokens });
        return true;
      })
      .catch(() => false)
      .finally(() => {
        refreshing = null;
      });
  return refreshing;
}
export async function apiWithStatus<T>(
  path: string,
  init: RequestInit = {},
  retried = false,
): Promise<{ data: T | undefined; status: number }> {
  const token = readSession()?.accessToken;
  const headers = new Headers(init.headers);
  if (!headers.has("Content-Type") && init.body)
    headers.set("Content-Type", "application/json");
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const response = await fetch(`${BASE}${path}`, {
    ...init,
    headers,
    cache: "no-store",
  });
  if (response.status === 401 && !retried && (await refreshSession()))
    return apiWithStatus<T>(path, init, true);
  if (response.status === 401) {
    clearSession();
    redirectToLogin();
  }
  if (!response.ok) {
    let payload: ApiErrorDto = {};
    try {
      payload = (await response.json()) as ApiErrorDto;
    } catch {
      /* odpowiedź backendu nie jest w formacie JSON */
    }
    throw Object.assign(
      new Error(
        payload.detail ?? payload.message ?? `Błąd API (${response.status})`,
      ),
      { status: response.status, payload },
    );
  }
  if (
    response.status === 204 ||
    !response.headers.get("content-type")?.includes("application/json")
  )
    return { data: undefined, status: response.status };
  return { data: (await response.json()) as T, status: response.status };
}
export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  return (await apiWithStatus<T>(path, init)).data as T;
}
// M2 — pobranie raportu CSV/PDF z zachowaniem tokenu Bearer.
export async function download(
  path: string,
  filename: string,
  retried = false,
): Promise<void> {
  const token = readSession()?.accessToken;
  const response = await fetch(`${BASE}${path}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
    cache: "no-store",
  });
  if (response.status === 401 && !retried && (await refreshSession()))
    return download(path, filename, true);
  if (response.status === 401) {
    clearSession();
    redirectToLogin();
    throw new Error("Sesja wygasła.");
  }
  if (!response.ok)
    throw new Error(`Nie udało się pobrać raportu (${response.status}).`);
  const url = URL.createObjectURL(await response.blob());
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}
export const json = (method: string, body?: unknown): RequestInit => ({
  method,
  ...(body === undefined ? {} : { body: JSON.stringify(body) }),
});
