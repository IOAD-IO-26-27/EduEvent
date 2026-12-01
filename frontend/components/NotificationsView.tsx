"use client";

import { useEffect, useState } from "react";
import { api, json } from "@/lib/api";
import type { NotificationDto, PageDto } from "@/lib/types";

// M2 / M7 INotifWidget — ten komponent wyświetla powiadomienia na /profile/notifications.
export function NotificationsView() {
  const [items, setItems] = useState<NotificationDto[]>([]);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState("");
  async function load(next = 1) {
    setPage(next);
    setError("");
    try {
      const result = await api<PageDto<NotificationDto>>(
        `/user/notifications?page=${next}&size=20`,
      );
      setItems(result.data ?? []);
      setTotal(result.pagination?.totalItems ?? 0);
    } catch (e) {
      setError((e as Error).message);
    }
  }
  useEffect(() => {
    void load();
  }, []);
  async function setRead(notificationId: number, read: boolean) {
    try {
      await api(
        "/user/notifications",
        json("PATCH", [{ notificationId, read }]),
      );
      setItems((rows) =>
        rows.map((n) => (n.id === notificationId ? { ...n, read } : n)),
      );
    } catch (e) {
      setError((e as Error).message);
    }
  }
  return (
    <section className="panel">
      <div className="section-heading">
        <div>
          <span className="eyebrow">twoje konto</span>
          <h2>Powiadomienia</h2>
        </div>
        <span className="muted">{total} razem</span>
      </div>
      {error && <p className="error">{error}</p>}
      {items.map((n, i) => (
        <article
          className={`notice ${n.read ? "" : "unread"}`}
          key={n.id ?? `${n.timestamp}-${i}`}
        >
          <div>
            <b>{n.title}</b>
            <p>{n.description}</p>
            <time className="muted">
              {new Date(n.timestamp * 1000).toLocaleString("pl-PL")}
            </time>
          </div>
          {n.id != null && (
            <button
              className="text-button"
              onClick={() => void setRead(n.id!, !n.read)}
            >
              {n.read
                ? "Oznacz jako nieprzeczytane"
                : "Oznacz jako przeczytane"}
            </button>
          )}
        </article>
      ))}
      {!items.length && !error && (
        <p className="muted">Nie masz powiadomień na tej stronie.</p>
      )}
      <div className="pagination">
        <button disabled={page <= 1} onClick={() => void load(page - 1)}>
          ← Poprzednia
        </button>
        <button
          disabled={page * 20 >= total}
          onClick={() => void load(page + 1)}
        >
          Następna →
        </button>
      </div>
    </section>
  );
}
