"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api, json } from "@/lib/api";
import { useAuth } from "@/components/AuthProvider";
import type { CategoryDto, EventDto } from "@/lib/types";

// M2 — pobieranie kategorii, walidacja w przeglądarce, tworzenie draft=true i publikacja draft=false.
export function EventForm({ event, id }: { event?: EventDto; id?: string }) {
  const [categories, setCategories] = useState<CategoryDto[]>([]);
  const [error, setError] = useState("");
  const [invalid, setInvalid] = useState(false);
  const [busy, setBusy] = useState(false);
  const router = useRouter();
  const { user } = useAuth();

  useEffect(() => {
    api<CategoryDto[]>("/event/categories")
      .then(setCategories)
      .catch(() => undefined);
  }, []);

  async function submit(data: FormData, action: "draft" | "publish" | "save") {
    const title = String(data.get("title") ?? "").trim();
    const description = String(data.get("description") ?? "").trim();
    const start = String(data.get("start") ?? "");
    const end = String(data.get("end") ?? "");
    const locationName = String(data.get("locationName") ?? "").trim();
    const selected = data.getAll("category").map(String);
    setError("");
    setInvalid(false);
    if (
      !title ||
      (action === "publish" &&
        (!description ||
          !start ||
          !end ||
          !locationName ||
          selected.length === 0 ||
          !data.get("seating") ||
          !data.get("latitude") ||
          !data.get("longitude")))
    ) {
      setInvalid(true);
      setError(
        action === "publish"
          ? "Uzupełnij tytuł, opis, oba terminy, lokalizację i kategorię przed publikacją."
          : "Tytuł wydarzenia jest wymagany.",
      );
      return;
    }
    setBusy(true);
    try {
      const location =
        data.get("latitude") && data.get("longitude")
          ? {
              lat: Number(data.get("latitude")),
              lon: Number(data.get("longitude")),
            }
          : undefined;
      const organizerUserId = event?.organizerUserId ?? user?.id;
      if (organizerUserId == null)
        throw new Error("Nie udało się odczytać ID organizatora z sesji JWT.");
      const payload = {
        title,
        description,
        startTimestamp: start
          ? Math.floor(new Date(start).getTime() / 1000)
          : undefined,
        endTimestamp: end
          ? Math.floor(new Date(end).getTime() / 1000)
          : undefined,
        locationName,
        location,
        seating: data.get("seating") ? Number(data.get("seating")) : undefined,
        category: selected,
        allowUnregistered: data.get("allowUnregistered") === "on",
        organizerUserId,
        draft: action === "draft" || !id,
      };
      if (!id) {
        // Issue draft=true przy każdym tworzeniu, nawet po wypełnieniu wszystkich pól.
        const created = await api<EventDto>(
          "/event",
          json("POST", { ...payload, draft: true }),
        );
        let createdId = created?.id;
        // OpenAPI nie opisuje treści odpowiedzi 201, a issue oczekuje EventSchema.
        if (createdId == null) {
          const list = await api<{ data: EventDto[] }>(
            `/event?organizerId=${organizerUserId}&page=1&size=100&sortBy=startTimestamp&sortOrder=desc`,
          );
          createdId = list.data?.find((e) => e.title === title && e.draft)?.id;
        }
        if (createdId == null)
          throw new Error(
            "Backend utworzył wydarzenie, ale nie zwrócił jego ID do przekierowania.",
          );
        if (action === "publish")
          await api(
            `/event/${createdId}`,
            json("PATCH", { ...payload, draft: false }),
          );
        router.push(`/event/${createdId}`);
      } else {
        await api(
          `/event/${id}`,
          json("PATCH", {
            ...payload,
            draft: action === "publish" ? false : event?.draft,
          }),
        );
        router.push(`/event/${id}`);
      }
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  const fieldClass = invalid ? "invalid" : "";
  const toDateInput = (seconds?: number) =>
    seconds ? new Date(seconds * 1000).toISOString().slice(0, 16) : "";
  return (
    <form
      className="panel event-form"
      action={(data) => void submit(data, "save")}
    >
      <label>
        Tytuł
        <input
          className={fieldClass}
          name="title"
          defaultValue={event?.title}
          placeholder="Np. Warsztaty projektowania"
        />
      </label>
      <label>
        Opis
        <textarea
          className={fieldClass}
          name="description"
          rows={5}
          defaultValue={event?.description}
        />
      </label>
      <div className="form-grid">
        <label>
          Rozpoczęcie
          <input
            className={fieldClass}
            type="datetime-local"
            name="start"
            defaultValue={toDateInput(event?.startTimestamp)}
          />
        </label>
        <label>
          Zakończenie
          <input
            className={fieldClass}
            type="datetime-local"
            name="end"
            defaultValue={toDateInput(event?.endTimestamp)}
          />
        </label>
        <label>
          Nazwa lokalizacji
          <input
            className={fieldClass}
            name="locationName"
            defaultValue={event?.locationName}
          />
        </label>
        <label>
          Limit miejsc
          <input
            type="number"
            min="1"
            name="seating"
            defaultValue={event?.seating}
          />
        </label>
        <label>
          Szerokość GPS
          <input
            type="number"
            step="any"
            name="latitude"
            defaultValue={event?.location?.lat}
          />
        </label>
        <label>
          Długość GPS
          <input
            type="number"
            step="any"
            name="longitude"
            defaultValue={event?.location?.lon}
          />
        </label>
      </div>
      <label>
        Kategorie
        <select multiple name="category" defaultValue={event?.category ?? []}>
          {categories.map((c) => (
            <option key={c} value={c}>
              {c}
            </option>
          ))}
        </select>
      </label>
      <label className="check">
        <input
          type="checkbox"
          name="allowUnregistered"
          defaultChecked={event?.allowUnregistered}
        />
        Obecność gości bez rejestracji dozwolona
      </label>
      {error && <p className="error">{error}</p>}
      <div className="form-actions">
        {!id && (
          <button
            type="button"
            disabled={busy}
            className="button secondary"
            onClick={(e) => {
              const f = e.currentTarget.form;
              if (f) void submit(new FormData(f), "draft");
            }}
          >
            Zapisz jako szkic
          </button>
        )}
        <button disabled={busy} className="button">
          {busy ? "Zapisywanie…" : id ? "Zapisz zmiany" : "Zapisz szkic"}
        </button>
        {id && (
          <button
            type="button"
            disabled={busy}
            className="button"
            onClick={(e) => {
              const f = e.currentTarget.form;
              if (f) void submit(new FormData(f), "publish");
            }}
          >
            Opublikuj
          </button>
        )}
      </div>
    </form>
  );
}
