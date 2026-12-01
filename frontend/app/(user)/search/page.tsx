"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { CategoryDto, EventDto, PageDto } from "@/lib/types";
import { EventList } from "@/components/EventList";
// M2 — wyszukiwanie tekstowe, filtry, sortowanie i stronicowanie po stronie serwera.
export default function SearchPage() {
  const [items, setItems] = useState<EventDto[]>([]),
    [categories, setCategories] = useState<CategoryDto[]>([]),
    [total, setTotal] = useState(0),
    [page, setPage] = useState(1),
    [error, setError] = useState("");
  const [search, setSearch] = useState(""),
    [category, setCategory] = useState<string[]>([]),
    [startDate, setStart] = useState(""),
    [endDate, setEnd] = useState(""),
    [organizerId, setOrganizer] = useState(""),
    [availableOnly, setAvailable] = useState(false),
    [sortBy, setSort] = useState("startTimestamp"),
    [sortOrder, setOrder] = useState("asc");
  useEffect(() => {
    api<CategoryDto[]>("/event/categories")
      .then(setCategories)
      .catch(() => setCategories([]));
  }, []);
  async function load(next = 1) {
    setError("");
    setPage(next);
    const q = new URLSearchParams({
      page: String(next),
      size: "12",
      sortBy,
      sortOrder,
    });
    if (search) q.set("search", search);
    category.forEach((c) => q.append("category", c));
    if (startDate)
      q.set(
        "startDate",
        String(Math.floor(new Date(startDate).getTime() / 1000)),
      );
    if (endDate)
      q.set("endDate", String(Math.floor(new Date(endDate).getTime() / 1000)));
    if (organizerId) q.set("organizerId", organizerId);
    if (availableOnly) q.set("availableOnly", "true");
    try {
      const result = await api<PageDto<EventDto>>(`/event?${q}`);
      setItems(result.data ?? []);
      setTotal(result.pagination?.totalItems ?? 0);
    } catch (e) {
      setError((e as Error).message);
      setItems([]);
      setTotal(0);
    }
  }
  useEffect(() => {
    void load(1);
  }, []);
  return (
    <>
      <div className="page-intro">
        <span className="eyebrow">KATALOG EDUEVENT</span>
        <h1>Odkrywaj wydarzenia</h1>
        <p>Znajdź spotkania dopasowane do Twoich zainteresowań.</p>
      </div>
      <div className="search-layout">
        <aside className="filters panel">
          <h3>Filtry</h3>
          <label>
            Szukaj
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Nazwa lub temat…"
            />
          </label>
          <label>
            Kategorie
            <select
              multiple
              value={category}
              onChange={(e) =>
                setCategory(
                  Array.from(e.target.selectedOptions, (o) => o.value),
                )
              }
            >
              <option value="" disabled>
                Wybierz kategorie
              </option>
              {categories.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </label>
          <div className="filter-pair">
            <label>
              Od
              <input
                type="date"
                value={startDate}
                onChange={(e) => setStart(e.target.value)}
              />
            </label>
            <label>
              Do
              <input
                type="date"
                value={endDate}
                onChange={(e) => setEnd(e.target.value)}
              />
            </label>
          </div>
          <label>
            Organizator ID
            <input
              value={organizerId}
              onChange={(e) => setOrganizer(e.target.value)}
              placeholder="Opcjonalnie"
            />
          </label>
          <label className="check">
            <input
              type="checkbox"
              checked={availableOnly}
              onChange={(e) => setAvailable(e.target.checked)}
            />
            Tylko z wolnymi miejscami
          </label>
          <label>
            Sortuj według
            <select value={sortBy} onChange={(e) => setSort(e.target.value)}>
              <option value="startTimestamp">Daty</option>
              <option value="title">Nazwy</option>
              <option value="seating">Liczby miejsc</option>
            </select>
          </label>
          <label>
            Kolejność
            <select
              value={sortOrder}
              onChange={(e) => setOrder(e.target.value)}
            >
              <option value="asc">Rosnąco</option>
              <option value="desc">Malejąco</option>
            </select>
          </label>
          <button className="button full" onClick={() => void load(1)}>
            Pokaż wyniki
          </button>
        </aside>
        <section className="results">
          <div className="results-bar">
            <span>
              {total} {total === 1 ? "wydarzenie" : "wydarzeń"}
            </span>
            <span>Strona {page}</span>
          </div>
          {error && <div className="alert">{error}</div>}
          <EventList events={items} />
          <div className="pagination">
            <button disabled={page <= 1} onClick={() => void load(page - 1)}>
              ← Poprzednia
            </button>
            <button
              disabled={items.length < 12 || page * 12 >= total}
              onClick={() => void load(page + 1)}
            >
              Następna →
            </button>
          </div>
        </section>
      </div>
    </>
  );
}
