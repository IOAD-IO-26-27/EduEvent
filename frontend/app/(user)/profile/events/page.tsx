"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { EventDto, PageDto, UserDto } from "@/lib/types";
import { useAuth } from "@/components/AuthProvider";
// M2 §6 — lista wydarzeń, w których użytkownik uczestniczy lub które organizuje.
export default function MyEvents() {
  const [events, setEvents] = useState<
      Array<{ event: EventDto; label: string }>
    >([]),
    [error, setError] = useState("");
  const { user } = useAuth();
  useEffect(() => {
    api<Array<{ event: EventDto; isReserve: boolean; canceled: boolean }>>(
      "/user/attendance",
    )
      .then(async (rows) => {
        const listed = rows
          .filter((r) => !r.canceled)
          .map((r) => ({
            event: r.event,
            label: r.isReserve ? "Lista rezerwowa" : "Zapisano się",
          }));
        if (user?.id) {
          const hosted = await api<PageDto<EventDto>>(
            `/event?organizerId=${user.id}&page=1&size=100`,
          );
          for (const event of hosted.data ?? [])
            if (!listed.some((row) => row.event.id === event.id))
              listed.push({ event, label: "Organizujesz" });
        }
        setEvents(listed);
      })
      .catch((e) => setError(e.message));
  }, [user?.id]);
  return (
    <>
      <div className="page-intro">
        <span className="eyebrow">TWOJA AKTYWNOŚĆ</span>
        <h1>Moje wydarzenia</h1>
        <p>Wydarzenia zapisane i organizowane.</p>
      </div>
      {error && <p className="error">{error}</p>}
      <div className="event-grid">
        {events.map(({ event, label }) => (
          <Link
            className="panel my-event"
            key={event.id}
            href={`/event/${event.id}`}
          >
            <span className="eyebrow">
              {event.draft ? "SZKIC" : "WYDARZENIE"}
            </span>
            <h3>{event.title}</h3>
            <span>{label}</span>
          </Link>
        ))}
      </div>
      {!events.length && !error && (
        <p className="muted">Nie masz jeszcze wydarzeń.</p>
      )}
    </>
  );
}
