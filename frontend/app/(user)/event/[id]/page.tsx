"use client";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { api, download } from "@/lib/api";
import { useAuth } from "@/components/AuthProvider";
import type { EventDto, ReportDto } from "@/lib/types";
import { EventActions } from "@/components/EventActions";
// M2 — szczegóły wydarzenia pokazują kategorię, limit miejsc, GPS, frekwencję i eksport raportu.
export default function EventDetail() {
  const { id } = useParams<{ id: string }>();
  const { user } = useAuth();
  const [event, setEvent] = useState<EventDto | null>(null),
    [report, setReport] = useState<ReportDto | null>(null),
    [error, setError] = useState(""),
    [reportError, setReportError] = useState("");
  useEffect(() => {
    api<EventDto>(`/event/${id}`)
      .then(setEvent)
      .catch((e) => setError(e.message));
  }, [id]);
  useEffect(() => {
    if (
      !event?.id ||
      !(user?.role === "administrator" || user?.id === event.organizerUserId)
    )
      return;
    api<ReportDto>(`/event/${id}/report`)
      .then(setReport)
      .catch(() => undefined);
  }, [id, event?.id, event?.organizerUserId, user?.id, user?.role]);
  async function exportReport(format: "csv" | "pdf") {
    try {
      setReportError("");
      await download(
        `/event/${id}/report/export?format=${format}`,
        `event-${id}-report.${format}`,
      );
    } catch (e) {
      setReportError((e as Error).message);
    }
  }
  if (error) return <div className="alert">{error}</div>;
  if (!event) return <p className="muted">Ładowanie wydarzenia…</p>;
  const ts = event.startTimestamp;
  return (
    <>
      <Link className="back-link" href="/">
        ← Wróć do katalogu
      </Link>
      <section className="detail-hero">
        <div className="detail-cover">
          <span>{event.category?.[0] ?? "EDUEVENT"}</span>
          <b>✳</b>
        </div>
        <div>
          <span className="eyebrow">
            {event.draft ? "SZKIC WYDARZENIA" : "WYDARZENIE"}
          </span>
          <h1>{event.title}</h1>
          <p className="muted">
            Organizator:{" "}
            <Link href={`/profile/${event.organizerUserId}`}>
              {event.organizer?.name ??
                event.organizer?.username ??
                `Użytkownik ${event.organizerUserId}`}
            </Link>
          </p>
          <p>{event.description}</p>
          <div className="detail-facts">
            <span>
              ◷ &nbsp;
              {ts
                ? new Date(ts * 1000).toLocaleString("pl-PL", {
                    dateStyle: "full",
                    timeStyle: "short",
                  })
                : "Termin wkrótce"}
            </span>
            <span>⌖ &nbsp;{event.locationName ?? "Miejsce wkrótce"}</span>
            <span>
              ♧ &nbsp;
              {event.seating ? `${event.seating} miejsc` : "Bez limitu miejsc"}
            </span>
          </div>
          {event.location && (
            <p className="muted">
              GPS: {event.location.lat}, {event.location.lon}
            </p>
          )}
          <EventActions event={event} onUpdate={setEvent} />
        </div>
      </section>
      {report && (
        <section className="panel report">
          <div>
            <span className="eyebrow">PODSUMOWANIE</span>
            <h2>Frekwencja</h2>
          </div>
          <div className="stats">
            {[
              ["Zapisani", report.totalRegistered],
              ["Rezerwowi", report.totalReserve],
              ["Rezygnacje", report.totalCanceled],
              ["Obecni", report.totalAttended],
              ["Goście", report.unregisteredGuestsAttended ?? 0],
            ].map(([k, v]) => (
              <div key={k}>
                <b>{v}</b>
                <span>{k}</span>
              </div>
            ))}
          </div>
          {reportError && <p className="error">{reportError}</p>}
          <div className="form-actions">
            <button
              className="button secondary"
              onClick={() => void exportReport("csv")}
            >
              Pobierz CSV
            </button>
            <button
              className="button secondary"
              onClick={() => void exportReport("pdf")}
            >
              Pobierz PDF
            </button>
          </div>
        </section>
      )}
    </>
  );
}
