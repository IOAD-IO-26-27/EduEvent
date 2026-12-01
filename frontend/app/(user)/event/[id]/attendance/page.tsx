"use client";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { api, json } from "@/lib/api";
import type { AttendanceDto } from "@/lib/types";
// M2 — lista obecności dla organizatora i ręczne potwierdzanie obecności.
export default function Attendance() {
  const { id } = useParams<{ id: string }>();
  const [rows, setRows] = useState<AttendanceDto[]>([]),
    [error, setError] = useState("");
  async function load() {
    try {
      setRows(await api<AttendanceDto[]>(`/event/${id}/attendance`));
    } catch (e) {
      setError((e as Error).message);
    }
  }
  useEffect(() => {
    void load();
  }, [id]);
  async function confirm(userId?: number) {
    if (userId == null) return;
    try {
      await api(
        `/event/${id}/attendance`,
        json("PATCH", [{ userId, attendance: true }]),
      );
      await load();
    } catch (e) {
      setError((e as Error).message);
    }
  }
  return (
    <>
      <div className="page-intro">
        <span className="eyebrow">NARZĘDZIA ORGANIZATORA</span>
        <h1>Lista obecności</h1>
        <a href={`/event/${id}/attendance/code`}>Formularz kodu obecności →</a>
      </div>
      {error && <p className="error">{error}</p>}
      <section className="panel">
        {rows.map((r, i) => (
          <div className="attendee" key={r.user?.id ?? `guest-${i}`}>
            <span>
              {[r.user?.name, r.user?.surname].filter(Boolean).join(" ") ||
                r.user?.username ||
                [r.name, r.surname].filter(Boolean).join(" ") ||
                "Gość"}
            </span>
            <span>
              {r.joinTimestamp
                ? "Obecny"
                : r.isReserve
                  ? "Lista rezerwowa"
                  : "Zapisany"}
            </span>
            {r.user?.id != null && !r.joinTimestamp && (
              <button
                className="button small"
                onClick={() => void confirm(r.user?.id)}
              >
                Potwierdź
              </button>
            )}
          </div>
        ))}
        {!rows.length && <p className="muted">Brak zapisanych uczestników.</p>}
      </section>
    </>
  );
}
