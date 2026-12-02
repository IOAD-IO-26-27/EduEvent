import { describe, expect, test } from "bun:test"
import { createEventsApiClient } from "../_lib/api/events"
import { createApiTransport } from "../_lib/api/http"
import { changeCategory } from "../_lib/categories"
import { jsonResponse, mockFetch, type RecordedCall } from "./mockFetch"

function setup(respond: (call: RecordedCall) => Response) {
	const mock = mockFetch(respond)
	const events = createEventsApiClient(
		createApiTransport({
			baseUrl: "http://api.test",
			getToken: () => "jwt",
			fetchImpl: mock.fetch,
		}),
	)
	return { events, calls: mock.calls }
}

describe("Category management actions", () => {
	for (const name of ["", "  ", " Existing "]) {
		test(`rejects ${JSON.stringify(name)} without sending a PUT`, async () => {
			const { events, calls } = setup(() => jsonResponse([]))
			const result = await changeCategory(events, {
				type: "add",
				name,
				categories: ["Existing"],
			})
			expect(result).toMatchObject({ status: "invalid" })
			expect(calls).toHaveLength(0)
		})
	}

	test("adds a trimmed name and returns the refreshed list with success", async () => {
		const { events, calls } = setup(({ method }) =>
			jsonResponse(method === "PUT" ? ["New"] : ["Existing", "New"]),
		)
		const result = await changeCategory(events, {
			type: "add",
			name: " New ",
			categories: ["Existing"],
		})
		expect(calls.map(({ method }) => method)).toEqual(["PUT", "GET"])
		expect(calls[0].body).toEqual(["New"])
		expect(result).toEqual({
			status: "success",
			message: "Dodano kategorię.",
			categories: ["Existing", "New"],
		})
	})

	for (const added of [[], ["Other"]]) {
		test(`reports rejection when the API confirms ${JSON.stringify(added)}`, async () => {
			const { events, calls } = setup(() => jsonResponse(added))
			const result = await changeCategory(events, {
				type: "add",
				name: "New",
				categories: [],
			})
			expect(result).toEqual({
				status: "error",
				message: "Nie dodano kategorii. Serwer nie potwierdził dodania tej nazwy.",
			})
			expect(calls.map(({ method }) => method)).toEqual(["PUT"])
		})
	}

	for (const failure of [401, 409, 500, "network"] as const) {
		test(`reports PUT failure for ${failure}`, async () => {
			const { events, calls } = setup(() => {
				if (failure === "network") throw new TypeError("fetch failed")
				return jsonResponse({}, failure)
			})
			const result = await changeCategory(events, {
				type: "add",
				name: "New",
				categories: [],
			})
			expect(result).toMatchObject({ status: "error" })
			if (result.status !== "error") throw new Error("Expected PUT failure")
			expect(result.message).toContain("Nie dodano kategorii.")
			expect(calls.map(({ method }) => method)).toEqual(["PUT"])
		})
	}

	test("cancelling confirmation sends no DELETE", async () => {
		const { events, calls } = setup(() => jsonResponse([]))
		const result = await changeCategory(events, {
			type: "delete",
			name: "Existing",
			confirm: () => false,
		})
		expect(result).toEqual({ status: "cancelled" })
		expect(calls).toHaveLength(0)
	})

	for (const confirmed of [true, false]) {
		test(`refreshes after DELETE and reports confirmation: ${confirmed}`, async () => {
			const remaining = confirmed ? ["Other"] : ["Existing", "Other"]
			const deleted = confirmed ? ["Existing"] : []
			const { events, calls } = setup(({ method }) =>
				jsonResponse(method === "DELETE" ? deleted : remaining),
			)
			const result = await changeCategory(events, {
				type: "delete",
				name: "Existing",
				confirm: () => true,
			})
			expect(calls.map(({ method }) => method)).toEqual(["DELETE", "GET"])
			expect(calls[0].body).toEqual(["Existing"])
			expect(result).toEqual({
				status: confirmed ? "success" : "error",
				message: confirmed ? "Usunięto kategorię." : "Nie usunięto kategorii.",
				categories: remaining,
			})
		})
	}
})
