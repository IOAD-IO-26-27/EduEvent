import Link from "next/link";
import type { EventDto } from "@/lib/types";
export function EventList({ events }: { events: EventDto[] }) {
  if (!events.length)
    return (
      <div className="empty">
        <div className="empty-icon">✳</div>
        <h3>Brak wydarzeń</h3>
        <p>
          Zmień filtry lub wróć później — nowe wydarzenia pojawią się tutaj.
        </p>
      </div>
    );
  return (
    <div className="event-grid">
      {events.map((event, i) => (
        <Link className="event-card" href={`/event/${event.id}`} key={event.id}>
          <div className={`event-cover cover-${i % 4}`}>
            <span>{event.category?.[0] ?? "Wydarzenie"}</span>
            <b>↗</b>
          </div>
          <div className="event-content">
            <div className="muted">
              {event.startTimestamp
                ? new Date(event.startTimestamp * 1000).toLocaleString(
                    "pl-PL",
                    { dateStyle: "medium", timeStyle: "short" },
                  )
                : "Termin wkrótce"}
            </div>
            <h3>{event.title}</h3>
            <p>{event.locationName ?? "Lokalizacja nieustalona"}</p>
            <div className="event-foot">
              <span>
                ◷ &nbsp;
                {event.organizer?.name ??
                  event.organizer?.username ??
                  "Organizator"}
              </span>
              <span>
                {event.seating ? `${event.seating} miejsc` : "Bez limitu"}
              </span>
            </div>
          </div>
        </Link>
      ))}
    </div>
  );
}
