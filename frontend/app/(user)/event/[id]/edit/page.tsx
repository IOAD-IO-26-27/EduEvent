"use client";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { EventForm } from "@/components/EventForm";
import type { EventDto } from "@/lib/types";
// M2 — właściciel lub administrator edytuje wydarzenie; usunięcie wymaga potwierdzenia.
export default function EditEvent() {
  const { id } = useParams<{ id: string }>(),
    router = useRouter();
  const [event, setEvent] = useState<EventDto | null>(null),
    [error, setError] = useState("");
  useEffect(() => {
    api<EventDto>(`/event/${id}`)
      .then(setEvent)
      .catch((e) => setError(e.message));
  }, [id]);
  async function remove() {
    if (!window.confirm("Czy na pewno usunąć lub odwołać to wydarzenie?"))
      return;
    try {
      await api(`/event/${id}`, { method: "DELETE" });
      router.push("/");
    } catch (e) {
      setError((e as Error).message);
    }
  }
  return (
    <>
      <div className="page-intro">
        <span className="eyebrow">ZARZĄDZANIE</span>
        <h1>Edytuj wydarzenie</h1>
      </div>
      {error && <p className="error">{error}</p>}
      {event && (
        <>
          <EventForm event={event} id={id} />
          <button className="danger-button" onClick={() => void remove()}>
            Usuń / odwołaj wydarzenie
          </button>
        </>
      )}
    </>
  );
}
