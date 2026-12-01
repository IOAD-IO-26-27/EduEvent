import { describe, expect, test } from "bun:test"
import { checkAdminAccess } from "../_lib/checkAdminAccess"
import { jsonResponse, mockFetch } from "./mockFetch"

const baseUrl = "https://api.test/v1"

describe("admin access verification", () => {
	test("requires a shared token before contacting the API", async () => {
		const mock = mockFetch(() => jsonResponse([]))
		const result = await checkAdminAccess(new AbortController().signal, {
			baseUrl: undefined,
			getToken: () => null,
			fetchImpl: mock.fetch,
		})
		expect(result).toBe("no_session")
		expect(mock.calls).toHaveLength(0)
	})

	test("accepts an empty authorized page with a bounded Bearer request", async () => {
		const mock = mockFetch(() => jsonResponse([]))
		const result = await checkAdminAccess(new AbortController().signal, {
			baseUrl,
			getToken: async () => "shared-jwt",
			fetchImpl: mock.fetch,
		})
		expect(result).toBe("granted")
		expect(mock.calls).toHaveLength(1)
		expect(mock.calls[0].method).toBe("GET")
		expect(mock.calls[0].url).toBe(`${baseUrl}/admin/user?page=1&size=1`)
		expect(mock.calls[0].headers.get("Authorization")).toBe("Bearer shared-jwt")
	})

	test("denies 401 and 403 during the initial probe", async () => {
		for (const status of [401, 403]) {
			const mock = mockFetch(() => new Response(null, { status }))
			const result = await checkAdminAccess(new AbortController().signal, {
				baseUrl,
				getToken: () => "shared-jwt",
				fetchImpl: mock.fetch,
			})
			expect(result).toBe("denied")
		}
	})

	test("fails closed on network errors and unexpected data, then allows a retry", async () => {
		const mock = mockFetch(() => {
			if (mock.calls.length === 1) throw new TypeError("offline")
			return jsonResponse(mock.calls.length === 2 ? {} : [])
		})
		const config = {
			baseUrl,
			getToken: () => "shared-jwt",
			fetchImpl: mock.fetch,
		}
		expect(
			await checkAdminAccess(new AbortController().signal, config),
		).toBe("error")
		expect(
			await checkAdminAccess(new AbortController().signal, config),
		).toBe("error")
		expect(
			await checkAdminAccess(new AbortController().signal, config),
		).toBe("granted")
	})

	test("ignores an obsolete grant after the session changes", async () => {
		const controller = new AbortController()
		const mock = mockFetch(() => {
			controller.abort()
			return jsonResponse([])
		})
		await expect(
			checkAdminAccess(controller.signal, {
				baseUrl,
				getToken: () => "old-jwt",
				fetchImpl: mock.fetch,
			}),
		).rejects.toMatchObject({ name: "AbortError" })
	})
})
