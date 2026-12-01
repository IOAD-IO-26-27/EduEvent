"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api, apiWithStatus } from "@/lib/api";
import { useAuth } from "@/components/AuthProvider";
import type { EventDto } from "@/lib/types";

// M2 — issue M2 wskazuje PATCH /event/{id}/attendance do zapisu i rezygnacji.
export function EventActions({
  event,
  onUpdate,
}: {
  event: EventDto;
  onUpdate: (event: EventDto) => void;
}) {
  const { user } = useAuth();
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const owner = user?.id != null && user.id === event.organizerUserId;
  useEffect(() => {
    if (!user || !event.id) return;
    api<{ isReserve: boolean; attendanceMarked: boolean }>(
      `/event/${event.id}/attendance/user`,
    )
      .then((result) =>
        onUpdate({
          ...event,
          registered: true,
          attendanceStatus: result.isReserve
            ? "registered_reserve"
            : "registered_main",
        }),
      )
      .catch(() => onUpdate({ ...event, registered: false }));
    // Sprawdź ponownie zapis, gdy zmieni się wydarzenie albo zalogowany użytkownik.
  }, [event.id, user?.id]);

  async function toggle() {
    if (!user) {
      router.push(`/login?next=${encodeURIComponent(location.pathname)}`);
      return;
    }
    if (!event.id) return;
    setBusy(true);
    setMessage("");
    try {
      if (event.registered) {
        await api(`/event/${event.id}/attendance`, {
          method: "PATCH",
          body: JSON.stringify({ cancel: true }),
          headers: { "Content-Type": "application/json" },
        });
        onUpdate({ ...event, registered: false, attendanceStatus: undefined });
        setMessage("Rezygnacja z udziału została zapisana.");
      } else {
        const result = await apiWithStatus<{
          status?: string;
          attendanceStatus?: string;
        }>(`/event/${event.id}/attendance`, {
          method: "PATCH",
          body: JSON.stringify({ cancel: false }),
          headers: { "Content-Type": "application/json" },
        });
        const attendanceStatus =
          result.data?.status ?? result.data?.attendanceStatus;
        const reserve =
          attendanceStatus === "registered_reserve" || result.status === 202;
        onUpdate({
          ...event,
          registered: true,
          attendanceStatus: reserve ? "registered_reserve" : "registered_main",
        });
        setMessage(
          reserve ? "Zapisano na listę rezerwową" : "Zapisano pomyślnie",
        );
      }
    } catch (e) {
      setMessage((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="action-stack">
      <button className="button" disabled={busy} onClick={() => void toggle()}>
        {busy
          ? "Zapisywanie…"
          : event.registered
            ? "Zrezygnuj z udziału"
            : "Zapisz się"}
      </button>
      {message && (
        <p className={message.startsWith("Błąd") ? "error" : "success"}>
          {message}
        </p>
      )}
      {(owner || user?.role === "administrator") && (
        <>
          <a className="button secondary" href={`/event/${event.id}/edit`}>
            Edytuj wydarzenie
          </a>
          <a href={`/event/${event.id}/attendance`}>
            Lista obecności i raport →
          </a>
        </>
      )}
    </div>
  );
}
