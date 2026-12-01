"use client";
import { useSearchParams } from "next/navigation";
// M2 §6 — strona powrotu z OAuth M5; wymiana kodu na token odbywa się po stronie backendu.
function CallbackState() {
  const q = useSearchParams(),
    error = q.get("error");
  return (
    <div className="panel">
      <span className="eyebrow">KALENDARZ</span>
      <h1>{error ? "Nie udało się połączyć" : "Kalendarz połączony"}</h1>
      <p>{error ?? "Możesz wrócić do ustawień konta."}</p>
      <a className="button" href="/profile/settings">
        Wróć do ustawień
      </a>
    </div>
  );
}
export default function OAuthCallback() {
  return (
    <Suspense fallback={<p>Ładowanie statusu połączenia…</p>}>
      <CallbackState />
    </Suspense>
  );
}
import { Suspense } from "react";
