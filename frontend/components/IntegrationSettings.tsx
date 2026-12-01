"use client";

import { useEffect, useState } from "react";
import { api, json } from "@/lib/api";

// M2 / M7: EmailSettingsToggle odczytuje i zapisuje GET/PATCH /user/settings.
export function EmailSettingsToggle() {
  const [enabled, setEnabled] = useState(false),
    [busy, setBusy] = useState(false),
    [message, setMessage] = useState("");
  useEffect(() => {
    api<{ emailNotifications: boolean }>("/user/settings")
      .then((s) => setEnabled(s.emailNotifications))
      .catch((e) => setMessage(e.message));
  }, []);
  async function change(value: boolean) {
    setBusy(true);
    setMessage("");
    try {
      await api("/user/settings", json("PATCH", { emailNotifications: value }));
      setEnabled(value);
      setMessage("Ustawienie zapisane.");
    } catch (e) {
      setMessage((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <section className="panel">
      <h2>Powiadomienia e-mail</h2>
      <label className="check">
        <input
          type="checkbox"
          checked={enabled}
          disabled={busy}
          onChange={(e) => void change(e.target.checked)}
        />
        Zezwól na wysyłanie powiadomień e-mail
      </label>
      {message && (
        <p className={message.includes("Błąd") ? "error" : "muted"}>
          {message}
        </p>
      )}
    </section>
  );
}

function vapidBytes(value: string) {
  const padded = value
    .replace(/-/g, "+")
    .replace(/_/g, "/")
    .padEnd(Math.ceil(value.length / 4) * 4, "=");
  return Uint8Array.from(atob(padded), (c) => c.charCodeAt(0));
}
// M2 / M7 INotificationsAPI — Service Worker przeglądarki obsługuje POST/PATCH/DELETE subskrypcji push.
export function WebPushSettings() {
  const [enabled, setEnabled] = useState(false),
    [busy, setBusy] = useState(false),
    [message, setMessage] = useState("");
  useEffect(() => {
    if ("serviceWorker" in navigator)
      navigator.serviceWorker
        .register("/sw.js")
        .then((r) => r.pushManager.getSubscription())
        .then((s) => setEnabled(!!s))
        .catch(() => undefined);
  }, []);
  async function change(value: boolean) {
    setBusy(true);
    setMessage("");
    try {
      if (!("serviceWorker" in navigator) || !("PushManager" in window))
        throw new Error("Ta przeglądarka nie obsługuje Web Push.");
      const registration = await navigator.serviceWorker.register("/sw.js");
      if (value) {
        const key = process.env.NEXT_PUBLIC_VAPID_PUBLIC_KEY;
        if (!key)
          throw new Error("Brak NEXT_PUBLIC_VAPID_PUBLIC_KEY w konfiguracji.");
        const permission = await Notification.requestPermission();
        if (permission !== "granted")
          throw new Error("Zezwól przeglądarce na powiadomienia.");
        const subscription = await registration.pushManager.subscribe({
          userVisibleOnly: true,
          applicationServerKey: vapidBytes(key),
        });
        const body = subscription.toJSON();
        if (!body.endpoint || !body.keys?.auth || !body.keys?.p256dh)
          throw new Error("Przeglądarka nie zwróciła pełnej subskrypcji.");
        await api(
          "/user/notifications/push",
          json("POST", { endpoint: body.endpoint, keys: body.keys }),
        );
        setEnabled(true);
        setMessage("Powiadomienia Web Push włączone.");
      } else {
        const subscription = await registration.pushManager.getSubscription();
        if (subscription) {
          await api(
            "/user/notifications/push",
            json("DELETE", subscription.endpoint),
          );
          await subscription.unsubscribe();
        }
        setEnabled(false);
        setMessage("Powiadomienia Web Push wyłączone.");
      }
    } catch (e) {
      setMessage((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <section className="panel">
      <h2>Powiadomienia Web Push</h2>
      <label className="check">
        <input
          type="checkbox"
          checked={enabled}
          disabled={busy}
          onChange={(e) => void change(e.target.checked)}
        />
        Otrzymuj powiadomienia w tej przeglądarce
      </label>
      {message && (
        <p className={message.includes("Błąd") ? "error" : "muted"}>
          {message}
        </p>
      )}
    </section>
  );
}

// M2 / M5 — status, łączenie, rozłączanie i synchronizacja kalendarzy przez OAuth.
export function IntegrationSettings() {
  const [status, setStatus] = useState<{ google: boolean; outlook: boolean }>({
    google: false,
    outlook: false,
  });
  const [message, setMessage] = useState("");
  async function load() {
    try {
      setStatus(await api<typeof status>("/integrations/oauth/status"));
    } catch (e) {
      setMessage((e as Error).message);
    }
  }
  useEffect(() => {
    void load();
  }, []);
  async function connect(provider: "google" | "outlook") {
    try {
      const result = await api<{ authorizationUrl: string }>(
        `/integrations/oauth/${provider}/connect`,
      );
      location.assign(result.authorizationUrl);
    } catch (e) {
      setMessage((e as Error).message);
    }
  }
  async function disconnect(provider: "google" | "outlook") {
    try {
      await api(`/integrations/oauth/${provider}/disconnect`, {
        method: "DELETE",
      });
      await load();
    } catch (e) {
      setMessage((e as Error).message);
    }
  }
  async function sync(provider: "google" | "outlook") {
    try {
      await api(`/integrations/calendar/${provider}/sync`, json("POST", {}));
      setMessage("Synchronizacja kalendarza została zlecona.");
    } catch (e) {
      setMessage((e as Error).message);
    }
  }
  return (
    <section className="panel">
      <h2>Kalendarze zewnętrzne</h2>
      <p className="muted">
        Połącz konto Google lub Microsoft Outlook, aby synchronizować
        wydarzenia.
      </p>
      {(["google", "outlook"] as const).map((provider) => (
        <div className="attendee" key={provider}>
          <b>
            {provider === "google" ? "Google Calendar" : "Microsoft Outlook"}
          </b>
          <span>{status[provider] ? "Połączono" : "Niepołączono"}</span>
          {status[provider] ? (
            <>
              <button
                className="button small"
                onClick={() => void sync(provider)}
              >
                Synchronizuj
              </button>
              <button
                className="text-button"
                onClick={() => void disconnect(provider)}
              >
                Odłącz
              </button>
            </>
          ) : (
            <button
              className="button small"
              onClick={() => void connect(provider)}
            >
              Połącz
            </button>
          )}
        </div>
      ))}
      {message && <p className="muted">{message}</p>}
    </section>
  );
}
