"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import type { EventDto, PageDto } from "@/lib/types";
import { EventList } from "@/components/EventList";
// M2 — strona główna pobiera nadchodzące wydarzenia przez GET /event.
export default function HomePage() {
  const [events, setEvents] = useState<EventDto[]>([]);
  const [error, setError] = useState("");
  useEffect(() => {
    const startDate = Math.floor(Date.now() / 1000);
    api<PageDto<EventDto>>(
      `/event?startDate=${startDate}&sortBy=startTimestamp&sortOrder=asc&page=1&size=6`,
    )
      .then((r) => setEvents(r.data ?? []))
      .catch((e) => setError(e.message));
  }, []);
  return (
    <>
      <section className="hero">
        <div className="hero-copy">
          <span className="eyebrow">WIEDZA SPOTYKA LUDZI</span>
          <h1>
            Znajdź wydarzenie,
            <br />
            <em>które cię inspiruje.</em>
          </h1>
          <p>
            Warsztaty, spotkania i konferencje. Odkrywaj, ucz się i poznawaj ludzi.
          </p>
          <div className="hero-actions">
            <Link className="button" href="/search">
              Odkrywaj wydarzenia <span>→</span>
            </Link>
            <Link className="button secondary" href="/calendar">
              Zobacz kalendarz
            </Link>
          </div>
        </div>
        <div className="hero-art">
          <div className="orbit orbit-a" />
          <div className="orbit orbit-b" />
          <div className="orbit-core">✳</div>
          <div className="floating-card float-one">✦ &nbsp;Ucz się razem</div>
          <div className="floating-card float-two">↗ &nbsp;Nowe możliwości</div>
        </div>
      </section>
      <div className="section-heading">
        <div>
          <span className="eyebrow">NAJBLIŻSZE SPOTKANIA</span>
          <h2>Nadchodzące wydarzenia</h2>
        </div>
        <Link href="/search">Zobacz wszystkie →</Link>
      </div>
      {error ? (
        <div className="alert">Nie udało się pobrać wydarzeń: {error}</div>
      ) : (
        <EventList events={events} />
      )}
    </>
  );
}
