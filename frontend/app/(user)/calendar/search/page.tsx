"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { CategoryDto, EventDto, PageDto } from "@/lib/types";
import { EventList } from "@/components/EventList";

// M2 — wyszukiwanie kalendarza obsługuje filtry kategorii, dat, organizatora i dostępności.
export default function CalendarSearch() {
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  const [organizerId, setOrganizer] = useState("");
  const [availableOnly, setAvailable] = useState(false);
  const [categories, setCategories] = useState<CategoryDto[]>([]);
  const [events, setEvents] = useState<EventDto[]>([]);
  const [error, setError] = useState("");
  useEffect(() => {
    api<CategoryDto[]>("/event/categories")
      .then(setCategories)
      .catch(() => setCategories([]));
  }, []);
  async function filter() {
    const q = new URLSearchParams({
      page: "1",
      size: "100",
      sortBy: "startTimestamp",
      sortOrder: "asc",
    });
    if (from)
      q.set("startDate", String(Math.floor(new Date(from).getTime() / 1000)));
    if (to) q.set("endDate", String(Math.floor(new Date(to).getTime() / 1000)));
    if (search) q.set("search", search);
    if (category) q.append("category", category);
    if (organizerId) q.set("organizerId", organizerId);
    if (availableOnly) q.set("availableOnly", "true");
    try {
      const result = await api<PageDto<EventDto>>(`/event?${q}`);
      setEvents(result.data ?? []);
      setError("");
    } catch (e) {
      setError((e as Error).message);
      setEvents([]);
    }
  }
  return (
    <>
      <div className="page-intro">
        <span className="eyebrow">KALENDARZ</span>
        <h1>Filtruj wydarzenia</h1>
        <p>
          Zawęź wydarzenia w kalendarzu według tematu, kategorii i dostępności.
        </p>
      </div>
      <div className="panel inline-filters">
        <label>
          Od
          <input
            type="date"
            value={from}
            onChange={(e) => setFrom(e.target.value)}
          />
        </label>
        <label>
          Do
          <input
            type="date"
            value={to}
            onChange={(e) => setTo(e.target.value)}
          />
        </label>
        <label>
          Szukaj
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Nazwa lub temat"
          />
        </label>
        <label>
          Kategoria
          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
          >
            <option value="">Wszystkie</option>
            {categories.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
        </label>
        <label>
          Organizator ID
          <input
            value={organizerId}
            onChange={(e) => setOrganizer(e.target.value)}
          />
        </label>
        <label className="check">
          <input
            type="checkbox"
            checked={availableOnly}
            onChange={(e) => setAvailable(e.target.checked)}
          />
          Wolne miejsca
        </label>
        <button className="button" onClick={() => void filter()}>
          Szukaj
        </button>
      </div>
      {error && <p className="error">{error}</p>}
      <EventList events={events} />
    </>
  );
}
