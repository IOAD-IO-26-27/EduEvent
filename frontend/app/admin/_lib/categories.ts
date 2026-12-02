import type { EventsApiClient } from "./api/events"
import { isApiError } from "./api/http"
import type { CategoryNamesDto } from "./api/types"

export type CategoryAction =
	| { type: "add"; name: string; categories: CategoryNamesDto }
	| { type: "delete"; name: string; confirm: () => boolean }

type CategoryResult =
	| { status: "invalid"; message: string }
	| {
			status: "success" | "error"
			message: string
			categories?: CategoryNamesDto | null
	  }
	| { status: "cancelled" }

export async function changeCategory(
	events: EventsApiClient,
	action: CategoryAction,
	signal?: AbortSignal,
): Promise<CategoryResult> {
	let category = action.name
	const adding = action.type === "add"
	if (adding) {
		category = category.trim()
		if (!category) {
			return { status: "invalid", message: "Wpisz nazwę kategorii." }
		}
		if (action.categories.includes(category)) {
			return { status: "invalid", message: "Ta kategoria już istnieje." }
		}
	} else if (!action.confirm()) {
		return { status: "cancelled" }
	}

	const failed = adding ? "Nie dodano kategorii." : "Nie usunięto kategorii."
	let changed: CategoryNamesDto
	try {
		changed = adding
			? await events.addCategories([category], signal)
			: await events.deleteCategories([category], signal)
	} catch (error) {
		if (adding && isApiError(error) && error.status === 409) {
			return {
				status: "error",
				message: "Nie dodano kategorii. Nazwa może już istnieć.",
			}
		}
		const detail = isApiError(error) ? error.message : ""
		return {
			status: "error",
			message: [failed, detail].filter(Boolean).join(" "),
		}
	}
	if (signal?.aborted) return { status: "cancelled" }

	const confirmed = changed.includes(category)
	if (adding && !confirmed) {
		return {
			status: "error",
			message: "Nie dodano kategorii. Serwer nie potwierdził dodania tej nazwy.",
		}
	}

	const categories = await events.listCategories(signal).catch(() => null)
	return {
		status: confirmed ? "success" : "error",
		message: confirmed
			? adding
				? "Dodano kategorię."
				: "Usunięto kategorię."
			: failed,
		categories,
	}
}
