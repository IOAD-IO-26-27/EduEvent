import type { ApiTransport } from "./http"
import type { CategoryNamesDto } from "./types"

const CATEGORIES_PATH = "/event/categories"

/** Client of IEventsAPI (Module 4) — deck slide 10 `EventsApiClient`. */
export interface EventsApiClient {
	listCategories(signal?: AbortSignal): Promise<CategoryNamesDto>
	/** Returns the categories the backend actually added (may be partial). */
	addCategories(names: CategoryNamesDto): Promise<CategoryNamesDto>
	/** Returns the categories the backend actually deleted (may be partial). */
	deleteCategories(names: CategoryNamesDto): Promise<CategoryNamesDto>
}

/**
 * All three operations, including `GET`, fall under the root-level bearer
 * requirement of openapi.yml, so each one goes through the transport's
 * mandatory `Authorization: Bearer <JWT>` path.
 */
export function createEventsApiClient(
	transport: ApiTransport,
): EventsApiClient {
	return {
		listCategories(signal) {
			return transport.json<CategoryNamesDto>({
				method: "GET",
				path: CATEGORIES_PATH,
				signal,
			})
		},
		addCategories(names) {
			return transport.json<CategoryNamesDto>({
				method: "PUT",
				path: CATEGORIES_PATH,
				body: names,
			})
		},
		deleteCategories(names) {
			return transport.json<CategoryNamesDto>({
				method: "DELETE",
				path: CATEGORIES_PATH,
				body: names,
			})
		},
	}
}
