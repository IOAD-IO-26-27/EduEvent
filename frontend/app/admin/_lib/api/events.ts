import type { ApiTransport, RequestOptions } from "./http"
import type { CategoryNamesDto } from "./types"

const CATEGORIES_PATH = "/event/categories"

/** Client of IEventsAPI (Module 4) — deck slide 10 `EventsApiClient`. */
export interface EventsApiClient {
	listCategories(signal?: AbortSignal): Promise<CategoryNamesDto>
	/** Returns the categories the backend actually added (may be partial). */
	addCategories(
		names: CategoryNamesDto,
		signal?: AbortSignal,
	): Promise<CategoryNamesDto>
	/** Returns the categories the backend actually deleted (may be partial). */
	deleteCategories(
		names: CategoryNamesDto,
		signal?: AbortSignal,
	): Promise<CategoryNamesDto>
}

/**
 * All three operations, including `GET`, fall under the root-level bearer
 * requirement of openapi.yml, so each one goes through the transport's
 * mandatory `Authorization: Bearer <JWT>` path.
 */
export function createEventsApiClient(
	transport: ApiTransport,
): EventsApiClient {
	async function requestCategories(
		options: Omit<RequestOptions, "path">,
	): Promise<CategoryNamesDto> {
		const names = await transport.json<unknown>({
			...options,
			path: CATEGORIES_PATH,
		})
		if (
			!Array.isArray(names) ||
			!names.every((name: unknown): name is string => typeof name === "string")
		) {
			throw new TypeError("Invalid event categories response")
		}
		return names
	}

	return {
		listCategories(signal) {
			return requestCategories({
				method: "GET",
				signal,
			})
		},
		addCategories(names, signal) {
			return requestCategories({
				method: "PUT",
				body: names,
				signal,
			})
		},
		deleteCategories(names, signal) {
			return requestCategories({
				method: "DELETE",
				body: names,
				signal,
			})
		},
	}
}
