import { describe, expect, test } from "bun:test"
import { readFileSync } from "node:fs"
import { fileURLToPath } from "node:url"
import { createApiTransport } from "../_lib/api/http"
import { createSearchAndReportsApiClient } from "../_lib/api/reports"
import type { SessionTokenProvider } from "../_lib/api/session"
import {
	formatCount,
	loadDashboard,
	toDashboardState,
	type DashboardState,
} from "../_lib/dashboard"
import { ADMIN_ROUTES } from "../_lib/routes"
import { jsonResponse, mockFetch, type RecordedCall } from "./mockFetch"

const BASE = "http://api.test"

interface ClientOptions {
	getToken?: SessionTokenProvider
	onUnauthorized?: () => void
}

function reportsClient(
	respond: (call: RecordedCall) => Response,
	options: ClientOptions = {},
) {
	const mock = mockFetch(respond)
	const transport = createApiTransport({
		baseUrl: BASE,
		getToken: options.getToken ?? (() => "jwt"),
		fetchImpl: mock.fetch,
		onUnauthorized: options.onUnauthorized,
	})
	const reports = createSearchAndReportsApiClient(transport)
	return { reports, calls: mock.calls }
}

function counterKeys(state: DashboardState): string[] {
	if (state.status !== "ready") throw new Error(`state: ${state.status}`)
	return state.counters.map((counter) => counter.key)
}

function errorKind(state: DashboardState): string | null {
	return state.status === "error" ? state.kind : null
}

const REQUIRED = {
	totalUsers: 120,
	totalEvents: 14,
	totalRegistrations: 300,
	totalAttendances: 250,
}

describe("DashboardPage.load (GET /admin/reports)", () => {
	test("fetches the report once with Bearer and no date filters", async () => {
		const { reports, calls } = reportsClient(() => jsonResponse(REQUIRED))
		const state = await loadDashboard(reports)
		expect(calls).toHaveLength(1)
		expect(calls[0].method).toBe("GET")
		expect(calls[0].url).toBe(`${BASE}/admin/reports`)
		expect(calls[0].headers.get("Authorization")).toBe("Bearer jwt")
		expect(state.status).toBe("ready")
	})

	test("shows the four required counters, omitting absent optional ones", async () => {
		const { reports } = reportsClient(() => jsonResponse(REQUIRED))
		const state = await loadDashboard(reports)
		if (state.status !== "ready") throw new Error(state.status)
		expect(state.counters.map((c) => [c.key, c.value])).toEqual([
			["totalUsers", 120],
			["totalEvents", 14],
			["totalRegistrations", 300],
			["totalAttendances", 250],
		])
		expect(state.allZero).toBe(false)
	})

	test("adds activeUsers and publishedEvents only when present", () => {
		const full = { ...REQUIRED, activeUsers: 80, publishedEvents: 9 }
		expect(counterKeys(toDashboardState(full))).toEqual([
			"totalUsers",
			"totalEvents",
			"totalRegistrations",
			"totalAttendances",
			"activeUsers",
			"publishedEvents",
		])

		const partial = counterKeys(
			toDashboardState({ ...REQUIRED, publishedEvents: 3 }),
		)
		expect(partial).toContain("publishedEvents")
		expect(partial).not.toContain("activeUsers")
	})

	test("an optional counter equal to 0 is still displayed", () => {
		const state = toDashboardState({ ...REQUIRED, activeUsers: 0 })
		if (state.status !== "ready") throw new Error(state.status)
		const active = state.counters.find((c) => c.key === "activeUsers")
		expect(active?.value).toBe(0)
	})

	test("empty data: null or counter-less bodies become the empty state", () => {
		expect(toDashboardState(null).status).toBe("empty")
		expect(toDashboardState({}).status).toBe("empty")
	})

	test("empty data: a successful response without a body is the empty state", async () => {
		const bodiless: (() => Response)[] = [
			() => new Response(null, { status: 200 }),
			() => new Response("", { status: 200 }),
			() => new Response(null, { status: 204 }),
			() => jsonResponse(null),
			() => jsonResponse({}),
		]
		for (const respond of bodiless) {
			const { reports, calls } = reportsClient(respond)
			expect((await loadDashboard(reports)).status).toBe("empty")
			expect(calls).toHaveLength(1)
		}
	})

	test("malformed non-empty JSON is still an error, not empty", async () => {
		const { reports } = reportsClient(
			() =>
				new Response("{not json", {
					status: 200,
					headers: { "Content-Type": "application/json" },
				}),
		)
		const state = await loadDashboard(reports)
		expect(state.status).toBe("error")
	})

	test("a whitespace-only HTTP 200 body is an API error, not empty data", async () => {
		for (const body of [" ", "\n", "\t", " \n\t", "\r\n"]) {
			const { reports, calls } = reportsClient(
				() =>
					new Response(body, {
						status: 200,
						headers: { "Content-Type": "application/json" },
					}),
			)
			const state = await loadDashboard(reports)
			expect(calls).toHaveLength(1)
			expect(state.status).toBe("error")
		}
	})

	test("a BOM-only HTTP 200 body is an API error", async () => {
		const { reports } = reportsClient(
			() =>
				new Response(Uint8Array.of(0xef, 0xbb, 0xbf), {
					headers: { "Content-Type": "application/json" },
				}),
		)
		expect((await loadDashboard(reports)).status).toBe("error")
	})

	test("all-zero counters are shown and flagged as an empty system", () => {
		const state = toDashboardState({
			totalUsers: 0,
			totalEvents: 0,
			totalRegistrations: 0,
			totalAttendances: 0,
		})
		if (state.status !== "ready") throw new Error(state.status)
		expect(state.counters).toHaveLength(4)
		expect(state.allZero).toBe(true)
	})

	test("a body missing a required counter is reported, not rendered", () => {
		const missing = { totalUsers: 1, totalEvents: 1, totalRegistrations: 1 }
		const wrongType = { ...REQUIRED, totalUsers: "5" }
		for (const body of [missing, wrongType, [], "x"]) {
			expect(errorKind(toDashboardState(body))).toBe("invalid")
		}
	})

	test("HTTP and network failures become an error state", async () => {
		const cases: [() => Response, string][] = [
			[() => new Response(null, { status: 500 }), "http"],
			[() => new Response(null, { status: 403 }), "forbidden"],
			[
				() => {
					throw new TypeError("offline")
				},
				"network",
			],
		]
		for (const [respond, kind] of cases) {
			const { reports } = reportsClient(respond)
			expect(errorKind(await loadDashboard(reports))).toBe(kind)
		}
	})

	test("401 publishes session expiry and yields an error state", async () => {
		let expired = 0
		const { reports } = reportsClient(
			() => new Response(null, { status: 401 }),
			{ onUnauthorized: () => (expired += 1) },
		)
		const state = await loadDashboard(reports)
		expect(expired).toBe(1)
		expect(errorKind(state)).toBe("unauthorized")
	})

	test("no request is sent without a shared session", async () => {
		const { reports, calls } = reportsClient(() => jsonResponse(REQUIRED), {
			getToken: () => null,
		})
		const state = await loadDashboard(reports)
		expect(calls).toHaveLength(0)
		expect(errorKind(state)).toBe("no_session")
	})

	test("a superseded load rejects with AbortError, never a stale state", async () => {
		const controller = new AbortController()
		const { reports } = reportsClient(() => {
			controller.abort()
			return jsonResponse(REQUIRED)
		})
		await expect(
			loadDashboard(reports, controller.signal),
		).rejects.toMatchObject({ name: "AbortError" })
	})

	test("small counts are formatted without separators", () => {
		expect(formatCount(0)).toBe("0")
		expect(formatCount(12)).toBe("12")
	})

	test("non-integer counters keep their reported precision", async () => {
		expect(formatCount(0.0001)).toBe("0,0001")
		expect(formatCount(2.5)).toBe("2,5")
		expect(formatCount(1e-25)).not.toBe("0")

		const { reports } = reportsClient(() =>
			jsonResponse({ ...REQUIRED, activeUsers: 0.0001 }),
		)
		const state = await loadDashboard(reports)
		if (state.status !== "ready") throw new Error(state.status)
		const active = state.counters.find((c) => c.key === "activeUsers")
		expect(active && formatCount(active.value)).toBe("0,0001")
	})

	test("values beyond 20 fraction digits are not rounded to another value", async () => {
		const zeros = (n: number) => "0".repeat(n)
		expect(formatCount(7e-21)).toBe(`0,${zeros(20)}7`)
		expect(formatCount(1.234567890123456e-15)).toBe(
			`0,${zeros(14)}1234567890123456`,
		)
		expect(formatCount(1e-25)).toBe(`0,${zeros(24)}1`)
		expect(formatCount(-0.5)).toBe("-0,5")

		const { reports } = reportsClient(() =>
			jsonResponse({ ...REQUIRED, totalUsers: 7e-21 }),
		)
		const state = await loadDashboard(reports)
		if (state.status !== "ready") throw new Error(state.status)
		const users = state.counters.find((c) => c.key === "totalUsers")
		expect(users?.value).toBe(7e-21)
		expect(users && formatCount(users.value)).toBe(`0,${zeros(20)}7`)
	})

	test("the localized display parses back to the exact reported number", () => {
		const values = [
			0.1,
			0.3,
			2.5,
			123.456,
			98765.4321,
			1e21,
			1.5e300,
			5e-324,
			7e-21,
			0.1 + 0.2,
			Number.MAX_SAFE_INTEGER,
			1234567.000001,
		]
		for (const value of values) {
			const shown = formatCount(value)
			const plain = shown.replace(/\s/g, "").replace(",", ".")
			expect(Number(plain)).toBe(value)
		}
		// Polish grouping for large integers is kept.
		expect(formatCount(12345).replace(/[  ]/g, " ")).toBe("12 345")
	})
})

describe("dashboard loading announcement", () => {
	const source = readFileSync(
		fileURLToPath(
			new URL("../_components/DashboardMetrics.tsx", import.meta.url),
		),
		"utf8",
	)

	test("a persistent live region sits outside the aria-busy section", () => {
		const live = source.indexOf('role="status" aria-live="polite"')
		const busy = source.indexOf("aria-busy=")
		expect(live !== -1).toBe(true)
		expect(busy > live).toBe(true)
		// The region text is driven by the loading state, so every load and
		// retry changes it from empty to the message.
		expect(source).toContain('loading ? "Ładowanie metryk…" : ""')
		expect(source.match(/Ładowanie metryk…/g)).toHaveLength(1)
	})
})

describe("dashboard quick navigation", () => {
	test("links to users, categories, reports and settings", () => {
		const source = readFileSync(
			fileURLToPath(new URL("../page.tsx", import.meta.url)),
			"utf8",
		)
		for (const key of ["users", "manage", "reports", "settings"] as const) {
			expect(source).toContain(`ADMIN_ROUTES.${key}`)
			expect(typeof ADMIN_ROUTES[key]).toBe("string")
		}
		expect(source).toContain("<DashboardMetrics />")
	})
})
