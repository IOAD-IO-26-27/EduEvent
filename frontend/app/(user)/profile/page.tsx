"use client";
import { useEffect, useState } from "react";
import { api, json } from "@/lib/api";
import type { UserDto } from "@/lib/types";
// M2 §6 — pobranie profilu przez GET /user i zapis zmian przez PATCH /user.
export default function Profile() {
  const [user, setUser] = useState<UserDto | null>(null),
    [error, setError] = useState(""),
    [saved, setSaved] = useState(false);
  useEffect(() => {
    api<UserDto>("/user")
      .then(setUser)
      .catch((e) => setError(e.message));
  }, []);
  async function save(data: FormData) {
    try {
      await api(
        "/user",
        json("PATCH", {
          name: String(data.get("name")),
          surname: String(data.get("surname")),
          profileUrl: String(data.get("profileUrl")),
          description: String(data.get("description")),
        }),
      );
      setUser(await api<UserDto>("/user"));
      setSaved(true);
    } catch (e) {
      setError((e as Error).message);
    }
  }
  if (!user)
    return (
      <div className="page-intro">
        <h1>twój profil</h1>
        {error ? <p className="error">{error}</p> : <p>Ładowanie profilu…</p>}
      </div>
    );
  return (
    <>
      <div className="page-intro">
        <span className="eyebrow">twoje konto</span>
        <h1>twój profil</h1>
        <p>Zarządzaj informacjami widocznymi w EduEvent.</p>
      </div>
      <form className="panel profile-form" action={save}>
        <div className="avatar">
          {(user.name ?? user.username).slice(0, 1).toUpperCase()}
        </div>
        <label>
          Nazwa użytkownika
          <input value={user.username} disabled />
        </label>
        <label>
          Imię
          <input name="name" defaultValue={user.name} />
        </label>
        <label>
          Nazwisko
          <input name="surname" defaultValue={user.surname} />
        </label>
        <label>
          Link do profilu
          <input name="profileUrl" defaultValue={user.profileUrl} />
        </label>
        <label>
          Opis
          <textarea name="description" defaultValue={user.description} />
        </label>
        {error && <p className="error">{error}</p>}
        {saved && <p className="success">Zmiany zapisane.</p>}
        <button className="button">Zapisz profil</button>
      </form>
    </>
  );
}
