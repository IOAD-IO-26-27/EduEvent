"use client";
import { useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { api, json } from "@/lib/api";
import { useAuth } from "@/components/AuthProvider";
import { userClaimsFromToken } from "@/lib/session";
import type { AuthTokensDto, UserDto } from "@/lib/types";
// M2 — obsługuje rejestrację, logowanie i oba kroki resetowania hasła.
export function AuthForm({
  mode,
}: {
  mode: "login" | "register" | "request-reset" | "confirm-reset";
}) {
  const [error, setError] = useState(""),
    [message, setMessage] = useState(""),
    [busy, setBusy] = useState(false);
  const router = useRouter(),
    params = useSearchParams(),
    { set } = useAuth();
  async function submit(form: FormData) {
    setBusy(true);
    setError("");
    setMessage("");
    try {
      if (mode === "login") {
        const r = await api<AuthTokensDto & { user?: UserDto }>(
          "/auth/login",
          json("POST", {
            email: String(form.get("email")),
            password: String(form.get("password")),
          }),
        );
        const claims = userClaimsFromToken(r.accessToken);
        set({
          ...r,
          user: { ...claims, ...r.user, username: r.user?.username ?? "" },
        });
        if (!r.user) {
          const user = await api<UserDto>("/user");
          set({ ...r, user: { ...claims, ...user } });
        }
        router.push(params.get("next") ?? "/");
      } else if (mode === "register") {
        await api(
          "/auth/register",
          json("POST", {
            email: String(form.get("email")),
            username: String(form.get("username")),
            password: String(form.get("password")),
            name: String(form.get("name") ?? ""),
            surname: String(form.get("surname") ?? ""),
          }),
        );
        setMessage("Konto utworzone. Możesz się teraz zalogować.");
        router.push("/login");
      } else if (mode === "request-reset") {
        await api(
          "/auth/password-reset/request",
          json("POST", { email: String(form.get("email")) }),
        );
        setMessage("Jeśli konto istnieje, wysłaliśmy instrukcję resetu hasła.");
      } else {
        const token = params.get("token") ?? String(form.get("token") ?? "");
        if (!token) throw new Error("Brak tokenu z linku resetującego.");
        await api(
          "/auth/password-reset/confirm",
          json("POST", { token, newPassword: String(form.get("password")) }),
        );
        setMessage("Hasło zmienione. Zaloguj się nowym hasłem.");
        router.push("/login");
      }
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  const titles = {
    login: "Witaj ponownie",
    register: "Dołącz do EduEvent",
    "request-reset": "Odzyskaj dostęp",
    "confirm-reset": "Ustaw nowe hasło",
  };
  return (
    <section className="auth-card panel">
      <span className="eyebrow">EDUEVENT</span>
      <h1>{titles[mode]}</h1>
      <p className="muted">
        {mode === "login"
          ? "Zaloguj się i bądź częścią społeczności."
          : "Uzupełnij dane, aby kontynuować."}
      </p>
      <form action={submit}>
        {mode === "register" && (
          <>
            <label>
              Nazwa użytkownika
              <input name="username" required minLength={3} />
            </label>
            <div className="form-grid">
              <label>
                Imię
                <input name="name" />
              </label>
              <label>
                Nazwisko
                <input name="surname" />
              </label>
            </div>
          </>
        )}
        {(mode === "login" ||
          mode === "register" ||
          mode === "request-reset") && (
          <label>
            E-mail
            <input type="email" name="email" required />
          </label>
        )}
        {mode === "confirm-reset" && !params.get("token") && (
          <label>
            Token resetujący
            <input name="token" required />
          </label>
        )}
        {(mode === "login" ||
          mode === "register" ||
          mode === "confirm-reset") && (
          <label>
            Hasło
            <input
              type="password"
              name="password"
              required
              minLength={mode === "register" ? 8 : 1}
            />
          </label>
        )}
        {error && <p className="error">{error}</p>}
        {message && <p className="success">{message}</p>}
        <button disabled={busy} className="button full">
          {busy
            ? "Proszę czekać…"
            : mode === "login"
              ? "Zaloguj się"
              : mode === "register"
                ? "Utwórz konto"
                : mode === "request-reset"
                  ? "Wyślij link"
                  : "Zmień hasło"}
        </button>
      </form>
      {mode === "login" && (
        <p className="auth-links">
          <Link href="/reset-password">Nie pamiętasz hasła?</Link> ·{" "}
          <Link href="/register">Utwórz konto</Link>
        </p>
      )}
      {mode === "register" && (
        <p className="auth-links">
          Masz już konto? <Link href="/login">Zaloguj się</Link>
        </p>
      )}
    </section>
  );
}
