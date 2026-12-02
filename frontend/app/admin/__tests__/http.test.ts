import { describe, expect, test } from "bun:test"
import { ApiError, buildUrl, createApiTransport } from "../_lib/api/http"
import {
	notifySessionExpired,
	notifySharedSessionChanged,
	onSessionExpired,
	onSharedSessionChanged,
	readSharedSessionToken,
	registerSessionTokenProvider,
	type SessionTokenProvider,
} from "../_lib/api/session"
import { jsonResponse, mockFetch, type MockFetch } from "./mockFetch"

const BASE = "http://api.test/v1"

const get = (path: string) => ({ method: "GET" as const, path })

function transportWith(
	mock: MockFetch,
	getToken: SessionTokenProvider = () => "t",
) {
	return createApiTransport({ baseUrl: BASE, getToken, fetchImpl: mock.fetch })
}

async function captureError(promise: Promise<unknown>): Promise<ApiError> {
	try {
		await promise
	} catch (error) {
		if (error instanceof ApiError) return error
		throw error
	}
	throw new Error("expected ApiError")
}

describe("buildUrl", () => {
	test("joins base and path, skips empty values, explodes arrays", () => {
		const url = buildUrl(`${BASE}/`, "/admin/user", {
			page: 2,
			size: 50,
			loginDisabled: false,
			username: undefined,
			name: null,
			permissions: ["admin", "organizer"],
		})
		const query =
			"page=2&size=50&loginDisabled=false" +
			"&permissions=admin&permissions=organizer"
		expect(url).toBe(`${BASE}/admin/user?${query}`)
		expect(buildUrl(BASE, "/admin/settings")).toBe(`${BASE}/admin/settings`)
	})
})

describe("ApiTransport", () => {
	test("attaches Authorization: Bearer <JWT> to protected requests", async () => {
		const mock = mockFetch(() => jsonResponse({ ok: true }))
		const transport = transportWith(mock, () => "jwt-1")
		await transport.json(get("/admin/settings"))
		expect(mock.calls[0].headers.get("Authorization")).toBe("Bearer jwt-1")
		expect(mock.calls[0].headers.get("Accept")).toBe("application/json")
	})

	test("optionalJson maps a bodiless success to null, keeps JSON and errors", async () => {
		const empty = transportWith(mockFetch(() => new Response(null)))
		expect(await empty.optionalJson(get("/admin/reports"))).toBeNull()

		const mock = mockFetch(() => jsonResponse({ totalUsers: 1 }))
		const transport = transportWith(mock)
		expect(await transport.optionalJson(get("/admin/reports"))).toEqual({
			totalUsers: 1,
		})
		expect(mock.calls[0].headers.get("Authorization")).toBe("Bearer t")
		expect(mock.calls[0].headers.get("Accept")).toBe("application/json")

		const broken = transportWith(mockFetch(() => new Response("{oops")))
		await expect(broken.optionalJson(get("/admin/reports"))).rejects.toThrow(
			SyntaxError,
		)

		const blank = transportWith(mockFetch(() => new Response(" \n\t")))
		await expect(blank.optionalJson(get("/admin/reports"))).rejects.toThrow(
			SyntaxError,
		)

		const failing = transportWith(
			mockFetch(() => new Response(null, { status: 500 })),
		)
		const error = await captureError(
			failing.optionalJson(get("/admin/reports")),
		)
		expect(error.kind).toBe("http")
	})

	test("supports async token providers", async () => {
		const mock = mockFetch(() => jsonResponse([]))
		const transport = transportWith(mock, async () => "jwt-2")
		await transport.json(get("/admin/user"))
		expect(mock.calls[0].headers.get("Authorization")).toBe("Bearer jwt-2")
	})

	test("does not send a protected request without a session", async () => {
		const mock = mockFetch(() => jsonResponse({}))
		const transport = transportWith(mock, () => null)
		const error = await captureError(transport.json(get("/admin/reports")))
		expect(error.kind).toBe("no_session")
		expect(mock.calls).toHaveLength(0)
	})

	test("treats a whitespace-only token as no session", async () => {
		const mock = mockFetch(() => jsonResponse([]))
		const transport = transportWith(mock, () => "  ")
		const error = await captureError(transport.json(get("/event/categories")))
		expect(error.kind).toBe("no_session")
		expect(mock.calls).toHaveLength(0)
	})

	test("binary and empty requests also require a session", async () => {
		const mock = mockFetch(() => new Response(null, { status: 200 }))
		const transport = transportWith(mock, () => undefined)
		const exportRequest = get("/admin/reports/export")
		const binaryError = await captureError(transport.binary(exportRequest))
		const patch = transport.empty({
			method: "PATCH",
			path: "/admin/settings",
			body: {},
		})
		const emptyError = await captureError(patch)
		expect(binaryError.kind).toBe("no_session")
		expect(emptyError.kind).toBe("no_session")
		expect(mock.calls).toHaveLength(0)
	})

	test("serializes JSON bodies with Content-Type", async () => {
		const mock = mockFetch(() => new Response(null, { status: 200 }))
		const transport = transportWith(mock)
		await transport.empty({
			method: "PATCH",
			path: "/admin/settings",
			body: { maxLoginAttempts: 5 },
		})
		expect(mock.calls[0].headers.get("Content-Type")).toBe("application/json")
		expect(mock.calls[0].headers.get("Authorization")).toBe("Bearer t")
		expect(mock.calls[0].body).toEqual({ maxLoginAttempts: 5 })
	})

	test("maps 401 to unauthorized and notifies the expiry hook", async () => {
		let expired = 0
		const mock = mockFetch(() => new Response(null, { status: 401 }))
		const transport = createApiTransport({
			baseUrl: BASE,
			getToken: () => "t",
			fetchImpl: mock.fetch,
			onUnauthorized: () => expired++,
		})
		const error = await captureError(transport.json(get("/admin/user")))
		expect(error.kind).toBe("unauthorized")
		expect(error.status).toBe(401)
		expect(expired).toBe(1)
	})

	test("maps 403, 404 and other statuses", async () => {
		for (const [status, kind] of [
			[403, "forbidden"],
			[404, "not_found"],
			[500, "http"],
		] as const) {
			const mock = mockFetch(() => new Response(null, { status }))
			const transport = transportWith(mock)
			const error = await captureError(transport.json(get("/admin/user/1")))
			expect(error.kind).toBe(kind)
			expect(error.status).toBe(status)
		}
	})

	test("reports network failures", async () => {
		const mock = mockFetch(() => {
			throw new TypeError("connection refused")
		})
		const transport = transportWith(mock)
		const error = await captureError(transport.json(get("/admin/reports")))
		expect(error.kind).toBe("network")
	})

	test("refuses to guess an API address when none is configured", async () => {
		const mock = mockFetch(() => jsonResponse({}))
		const transport = createApiTransport({
			baseUrl: undefined,
			getToken: () => "t",
			fetchImpl: mock.fetch,
		})
		const error = await captureError(transport.json(get("/admin/reports")))
		expect(error.kind).toBe("config")
		expect(mock.calls).toHaveLength(0)
	})
})

describe("shared session boundary", () => {
	test("no provider registered means no session", async () => {
		registerSessionTokenProvider(() => null)
		expect(await readSharedSessionToken()).toBeNull()
	})

	test("registered provider supplies the shared token", async () => {
		registerSessionTokenProvider(() => "shared-jwt")
		expect(await readSharedSessionToken()).toBe("shared-jwt")
		registerSessionTokenProvider(() => null)
	})

	test("expiry listeners can unsubscribe", () => {
		let calls = 0
		const off = onSessionExpired(() => calls++)
		notifySessionExpired()
		off()
		notifySessionExpired()
		expect(calls).toBe(1)
	})

	test("provider registration and token changes notify the guard", () => {
		let changes = 0
		const off = onSharedSessionChanged(() => changes++)
		registerSessionTokenProvider(() => "shared-jwt")
		notifySharedSessionChanged()
		off()
		registerSessionTokenProvider(() => null)
		expect(changes).toBe(2)
	})
})
