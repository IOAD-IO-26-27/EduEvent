"use client";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { EventDto } from "@/lib/types";
import { AttendanceCodeForm } from "@/components/AttendanceCodeForm";
// M2 — strona kodu obecności odczytuje z wydarzenia ustawienie allowUnregistered.
export default function AttendanceCode() {
  const { id } = useParams<{ id: string }>();
  const [e, setE] = useState<EventDto>();
  useEffect(() => {
    api<EventDto>(`/event/${id}`)
      .then(setE)
      .catch(() => undefined);
  }, [id]);
  return (
    <>
      <div className="page-intro">
        <span className="eyebrow">OBECNOŚĆ</span>
        <h1>Kod obecności</h1>
        <p>{e?.title}</p>
      </div>
      <AttendanceCodeForm id={id} allowUnregistered={e?.allowUnregistered} />
    </>
  );
}
