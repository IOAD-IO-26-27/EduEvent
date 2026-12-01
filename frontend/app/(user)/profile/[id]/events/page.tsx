"use client";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { EventDto, PageDto } from "@/lib/types";
import { EventList } from "@/components/EventList";
// M2 §6 — publiczna lista wydarzeń organizatora pobrana na podstawie jego profilu.
export default function PublicEvents() {
  const { id } = useParams<{ id: string }>();
  const [items, setItems] = useState<EventDto[]>([]);
  useEffect(() => {
    api<PageDto<EventDto>>(
      `/event?organizerId=${encodeURIComponent(id)}&page=1&size=100&sortBy=startTimestamp&sortOrder=asc`,
    )
      .then((r) => setItems(r.data ?? []))
      .catch(() => setItems([]));
  }, [id]);
  return (
    <>
      <div className="page-intro">
        <span className="eyebrow">ORGANIZATOR</span>
        <h1>Wydarzenia organizatora</h1>
      </div>
      <EventList events={items} />
    </>
  );
}
