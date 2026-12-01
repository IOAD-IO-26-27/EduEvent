"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { EventDto, PageDto } from "@/lib/types";
// M2 — kalendarz pobiera GET /event z zakresem startDate/endDate.
export default function CalendarPage() {
  const [date, setDate] = useState(() => new Date()),
    [events, setEvents] = useState<EventDto[]>([]),
    [error, setError] = useState("");
  const from = new Date(date.getFullYear(), date.getMonth(), 1),
    to = new Date(date.getFullYear(), date.getMonth() + 1, 0, 23, 59, 59);
  useEffect(() => {
    const q = new URLSearchParams({
      startDate: String(Math.floor(from.getTime() / 1000)),
      endDate: String(Math.floor(to.getTime() / 1000)),
      page: "1",
      size: "100",
      sortBy: "startTimestamp",
      sortOrder: "asc",
    });
    api<PageDto<EventDto>>(`/event?${q}`)
      .then((r) => setEvents(r.data ?? []))
      .catch((e) => setError(e.message));
  }, [date.getMonth(), date.getFullYear()]);
  const days = new Date(date.getFullYear(), date.getMonth() + 1, 0).getDate(),
    offset = (from.getDay() + 6) % 7;
  return (
    <>
      <div className="page-intro">
        <span className="eyebrow">PLANUJ SWÓJ CZAS</span>
        <h1>Kalendarz wydarzeń</h1>
        <p>Przeglądaj wydarzenia według terminów.</p>
      </div>
      <section className="panel calendar">
        <header>
          <button
            onClick={() =>
              setDate(new Date(date.getFullYear(), date.getMonth() - 1, 1))
            }
          >
            ←
          </button>
          <h2>
            {date.toLocaleDateString("pl-PL", {
              month: "long",
              year: "numeric",
            })}
          </h2>
          <button
            onClick={() =>
              setDate(new Date(date.getFullYear(), date.getMonth() + 1, 1))
            }
          >
            →
          </button>
          <Link href="/calendar/search" className="button secondary">
            Filtruj wydarzenia
          </Link>
        </header>
        <div className="calendar-grid">
          {["Pon", "Wt", "Śr", "Czw", "Pt", "Sob", "Ndz"].map((d) => (
            <b key={d}>{d}</b>
          ))}
          {Array.from({ length: offset }, (_, i) => (
            <span key={`x${i}`} />
          ))}
          {Array.from({ length: days }, (_, i) => {
            const n = i + 1,
              matched = events.filter((e) => {
                const t = e.startTimestamp;
                return t && new Date(t * 1000).getDate() === n;
              });
            return (
              <div className="calendar-day" key={n}>
                <b>{n}</b>
                {matched.slice(0, 2).map((e) => (
                  <Link key={e.id} href={`/event/${e.id}`} title={e.title}>
                    {e.title}
                  </Link>
                ))}
              </div>
            );
          })}
        </div>
        {error && <p className="error">{error}</p>}
      </section>
    </>
  );
}
