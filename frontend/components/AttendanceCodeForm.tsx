"use client";
import { useState } from "react";
import { api, json } from "@/lib/api";
// M2 — kod obecności uczestnika oraz opcjonalne potwierdzenie obecności niezarejestrowanego gościa.
export function AttendanceCodeForm({
  id,
  allowUnregistered = false,
}: {
  id: string;
  allowUnregistered?: boolean;
}) {
  const [message, setMessage] = useState(""),
    [error, setError] = useState("");
  async function submit(data: FormData) {
    const guest = data.get("guest") === "on";
    if (guest && (!data.get("name") || !data.get("surname"))) {
      setError("Podaj imię i nazwisko gościa.");
      return;
    }
    const body = guest
      ? {
          name: String(data.get("name")),
          surname: String(data.get("surname")),
          attendanceCode: String(data.get("code")),
        }
      : { attendanceCode: String(data.get("code")) };
    try {
      await api(`/event/${id}/attendance/user`, json("PUT", body));
      setMessage("Obecność została potwierdzona.");
      setError("");
    } catch (e) {
      setError((e as Error).message);
    }
  }
  return (
    <form className="panel" action={submit}>
      <h2>Potwierdź obecność</h2>
      <label>
        Kod obecności
        <input name="code" required />
      </label>
      {allowUnregistered && (
        <label className="check">
          <input type="checkbox" name="guest" />
          Jestem gościem bez rejestracji
        </label>
      )}
      {allowUnregistered && (
        <div className="form-grid">
          <label>
            Imię (gość)
            <input name="name" />
          </label>
          <label>
            Nazwisko (gość)
            <input name="surname" />
          </label>
        </div>
      )}
      {error && <p className="error">{error}</p>}
      {message && <p className="success">{message}</p>}
      <button className="button">Potwierdź</button>
    </form>
  );
}
