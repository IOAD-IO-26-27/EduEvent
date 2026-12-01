"use client";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { UserDto } from "@/lib/types";
// M2 §6 — publiczny profil pobierany przez GET /user/{id}; pokazuje też błąd 404.
export default function PublicProfile() {
  const { id } = useParams<{ id: string }>();
  const [user, setUser] = useState<UserDto | null>(null),
    [error, setError] = useState("");
  useEffect(() => {
    api<UserDto>(`/user/${id}`)
      .then(setUser)
      .catch((e) => setError(e.message));
  }, [id]);
  const name = user
    ? [user.name, user.surname].filter(Boolean).join(" ") || user.username
    : "";
  return (
    <>
      <div className="page-intro">
        <span className="eyebrow">SPOŁECZNOŚĆ</span>
        {user ? (
          <>
            <div className="avatar">{name.slice(0, 1).toUpperCase()}</div>
            <h1>{name}</h1>
            <p>{user.description}</p>
            {user.profileUrl && (
              <a href={user.profileUrl} target="_blank" rel="noreferrer">
                Profil zewnętrzny ↗
              </a>
            )}
            <p>
              <Link href={`/profile/${id}/events`}>
                Zobacz wydarzenia organizatora →
              </Link>
            </p>
          </>
        ) : (
          <>
            <h1>Profil użytkownika</h1>
            <p className="error">{error || "Ładowanie…"}</p>
          </>
        )}
      </div>
    </>
  );
}
