import { describe, expect, test } from "bun:test"
import { assertPaging } from "../_lib/api/accounts"
import { createApiTransport, isApiError } from "../_lib/api/http"
import { createAdminApi } from "../_lib/api/index"
import { filenameFromDisposition } from "../_lib/api/reports"
import type { SessionTokenProvider } from "../_lib/api/session"
import { readUserFilters } from "../manage/users/filters"
import { jsonResponse, mockFetch, type RecordedCall } from "./mockFetch"

const BASE = "http://api.test"

function setup(
	respond: (call: RecordedCall) => Response,
	getToken: SessionTokenProvider = () => "jwt",
) {
	const mock = mockFetch(respond)
	const transport = createApiTransport({
		baseUrl: BASE,
		getToken,
		fetchImpl: mock.fetch,
	})
	return { api: createAdminApi(transport), calls: mock.calls }
}

describe("AccountsApiClient (IAuthAPI, M3)", () => {
	test("listUsers sends server-side paging and filters and returns the array as-is", async () => {
		const users = [
			{
				userId: 1,
				username: "ala",
				createTimestamp: 1,
				lastUpdateTimestamp: 2,
			},
		]
		const { api, calls } = setup(() => jsonResponse(users))
		const result = await api.accounts.listUsers({
			page: 3,
			size: 100,
			loginDisabled: true,
			permissions: ["admin"],
		})
		const query = "page=3&size=100&loginDisabled=true&permissions=admin"
		expect(calls[0].method).toBe("GET")
		expect(calls[0].url).toBe(`${BASE}/admin/user?${query}`)
		expect(calls[0].headers.get("Authorization")).toBe("Bearer jwt")
		expect(result).toEqual(users)
	})

	test("paging outside the contract is rejected before any request", async () => {
		const { api, calls } = setup(() => jsonResponse([]))
		expect(() => assertPaging({ size: 0 })).toThrow()
		expect(() => assertPaging({ size: 101 })).toThrow()
		expect(() => assertPaging({ page: 0 })).toThrow()
		expect(() => assertPaging({ page: 1.5 })).toThrow()
		expect(() => assertPaging({ page: 1, size: 1 })).not.toThrow()
		expect(() => api.accounts.listUsers({ size: 500 })).toThrow()
		expect(calls).toHaveLength(0)
	})

	test("account form filters reach the server with exact query keys", async () => {
		const fields = new FormData()
		fields.set("username", " ala ")
		fields.set("name", "Alicja")
		fields.set("surname", "Kowalska")
		fields.set("loginDisabled", "false")
		fields.set("permissions", " admin, reports, admin, ")
		const dateKeys = [
			"startCreateDate",
			"endCreateDate",
			"startDeactivationDate",
			"endDeactivationDate",
			"startLastActivityDate",
			"endLastActivityDate",
		]
		const start = "2026-03-01T08:30"
		const end = "2026-03-02T08:30"
		dateKeys.forEach((key, index) => fields.set(key, index % 2 ? end : start))

		const { api, calls } = setup(() => jsonResponse([]))
		await api.accounts.listUsers({
			page: 1,
			size: 20,
			...readUserFilters(fields),
		})
		const query = new URL(calls[0].url).searchParams
		expect(query.get("page")).toBe("1")
		expect(query.get("size")).toBe("20")
		expect(query.get("username")).toBe("ala")
		expect(query.get("name")).toBe("Alicja")
		expect(query.get("surname")).toBe("Kowalska")
		expect(query.get("loginDisabled")).toBe("false")
		expect(query.getAll("permissions")).toEqual(["admin", "reports"])
		dateKeys.forEach((key, index) => {
			expect(query.get(key)).toBe(String(Date.parse(index % 2 ? end : start)))
		})
	})

	test("account form rejects inverted ranges and permits open ranges", () => {
		const fields = new FormData()
		fields.set("startCreateDate", "2026-03-02T08:30")
		fields.set("endCreateDate", "2026-03-01T08:30")
		expect(() => readUserFilters(fields)).toThrow()
		fields.delete("startCreateDate")
		const query = readUserFilters(fields)
		expect(query.startCreateDate).toBeUndefined()
		expect(query.endCreateDate).toBe(Date.parse("2026-03-01T08:30"))
		expect(query.loginDisabled).toBeUndefined()
		expect(query.permissions).toBeUndefined()
	})

	test("getUser, getLoginHistory and updateUser target /admin/user/{id}", async () => {
		const { api, calls } = setup((call) => {
			if (call.method === "PATCH") return new Response(null, { status: 200 })
			return jsonResponse(call.url.endsWith("/logins") ? [] : {})
		})
		await api.accounts.getUser("15")
		await api.accounts.getLoginHistory("15")
		await api.accounts.updateUser("15", { allowLogin: true })
		expect(calls.map((c) => `${c.method} ${c.url}`)).toEqual([
			`GET ${BASE}/admin/user/15`,
			`GET ${BASE}/admin/user/15/logins`,
			`PATCH ${BASE}/admin/user/15`,
		])
		expect(calls[2].body).toEqual({ allowLogin: true })
	})

	test("deactivateUsers sends numeric IDs and reads the successful subset", async () => {
		const { api, calls } = setup(() => jsonResponse([42]))
		const done = await api.accounts.deactivateUsers([17, 42])
		expect(calls[0].method).toBe("DELETE")
		expect(calls[0].url).toBe(`${BASE}/admin/user`)
		expect(calls[0].headers.get("Authorization")).toBe("Bearer jwt")
		expect(calls[0].body).toEqual([17, 42])
		expect(done).toEqual([42])
	})

	test("single-account deactivation sends one numeric ID and accepts an empty result", async () => {
		const { api, calls } = setup(() => jsonResponse([]))
		expect(await api.accounts.deactivateUsers([42])).toEqual([])
		expect(calls[0].body).toEqual([42])
	})

	test("deactivateUsers rejects string IDs and a wrapped response", async () => {
		for (const result of [["42"], { ids: [42] }]) {
			const { api } = setup(() => jsonResponse(result))
			await expect(api.accounts.deactivateUsers([42])).rejects.toThrow(
				TypeError,
			)
		}
	})
})

describe("EventsApiClient (IEventsAPI, M4)", () => {
	test("GET/PUT/DELETE /event/categories, each with Bearer", async () => {
		const { api, calls } = setup((call) => {
			return jsonResponse(call.method === "GET" ? ["Sport"] : call.body)
		})
		expect(await api.events.listCategories()).toEqual(["Sport"])
		expect(await api.events.addCategories(["Nauka"])).toEqual(["Nauka"])
		expect(await api.events.deleteCategories(["Sport"])).toEqual(["Sport"])
		expect(calls.map((c) => c.method)).toEqual(["GET", "PUT", "DELETE"])
		expect(calls[1].body).toEqual(["Nauka"])
		expect(calls[2].body).toEqual(["Sport"])
		for (const call of calls) {
			expect(call.url).toBe(`${BASE}/event/categories`)
			expect(call.headers.get("Authorization")).toBe("Bearer jwt")
		}
	})

	test("category mutations preserve partial results and reject malformed data", async () => {
		const { api } = setup((call) =>
			jsonResponse(call.method === "PUT" ? ["Nauka"] : "Sport"),
		)
		expect(await api.events.addCategories(["Nauka", "Sport"])).toEqual([
			"Nauka",
		])
		await expect(api.events.deleteCategories(["Sport"])).rejects.toThrow(
			TypeError,
		)
	})

	test("categorization conflict is available to the caller", async () => {
		const { api } = setup(() => jsonResponse({}, 409))
		const error = await api.events
			.addCategories(["Nauka"])
			.catch((cause: unknown) => cause)
		expect(isApiError(error) && error.status).toBe(409)
	})

	test("no category request, including GET, is sent without a token", async () => {
		const { api, calls } = setup(
			() => jsonResponse(["Sport"]),
			() => null,
		)
		const errors = await Promise.all([
			api.events.listCategories().catch((e: unknown) => e),
			api.events.addCategories(["Nauka"]).catch((e: unknown) => e),
			api.events.deleteCategories(["Sport"]).catch((e: unknown) => e),
		])
		for (const error of errors) {
			expect(isApiError(error) && error.kind).toBe("no_session")
		}
		expect(calls).toHaveLength(0)
	})
})

describe("SearchAndReportsApiClient (ISearchReportsAPI, M6)", () => {
	test("getSystemReport passes optional date filters only when set", async () => {
		const report = {
			totalUsers: 1,
			totalEvents: 2,
			totalRegistrations: 3,
			totalAttendances: 4,
		}
		const { api, calls } = setup(() => jsonResponse(report))
		expect(await api.reports.getSystemReport()).toEqual(report)
		await api.reports.getSystemReport({ startDate: 100, endDate: 200 })
		const dated = `${BASE}/admin/reports?startDate=100&endDate=200`
		expect(calls[0].url).toBe(`${BASE}/admin/reports`)
		expect(calls[1].url).toBe(dated)
	})

	test("exportSystemReport downloads an authorized binary with filename", async () => {
		const headers = {
			"Content-Type": "text/csv",
			"Content-Disposition": 'attachment; filename="raport.csv"',
		}
		const { api, calls } = setup(() => {
			return new Response("a,b\n1,2\n", { status: 200, headers })
		})
		const file = await api.reports.exportSystemReport("csv")
		expect(calls[0].url).toBe(`${BASE}/admin/reports/export?format=csv`)
		expect(calls[0].headers.get("Authorization")).toBe("Bearer jwt")
		expect(calls[0].headers.get("Accept")).toBe("text/csv")
		expect(file.filename).toBe("raport.csv")
		expect(file.contentType).toBe("text/csv")
		expect(await file.blob.text()).toBe("a,b\n1,2\n")
	})

	test("PDF export falls back to a default filename", async () => {
		const pdfBytes = new Uint8Array([37, 80, 68, 70])
		// Content-Disposition is deliberately absent to exercise the fallback.
		const headers = { "Content-Type": "application/pdf" }
		const { api, calls } = setup(() => {
			return new Response(pdfBytes, { status: 200, headers })
		})
		const file = await api.reports.exportSystemReport("pdf")
		expect(calls[0].url).toBe(`${BASE}/admin/reports/export?format=pdf`)
		expect(calls[0].headers.get("Accept")).toBe("application/pdf")
		expect(file.filename).toBe("eduevent-raport.pdf")
		expect(file.contentType).toBe("application/pdf")
	})

	test("export keeps an absent media type empty instead of assuming one", async () => {
		const pdfBytes = new Uint8Array([37, 80, 68, 70])
		const { api } = setup(() => new Response(pdfBytes, { status: 200 }))
		const file = await api.reports.exportSystemReport("pdf")
		expect(file.contentType).toBe("")
	})

	test("filenameFromDisposition handles RFC 5987 and plain values", () => {
		const encoded = "attachment; filename*=UTF-8''raport%202026.pdf"
		const plain = "attachment; filename=r.csv"
		expect(filenameFromDisposition(encoded, "x")).toBe("raport 2026.pdf")
		expect(filenameFromDisposition(plain, "x")).toBe("r.csv")
		expect(filenameFromDisposition("attachment", "x")).toBe("x")
		expect(filenameFromDisposition(null, "x")).toBe("x")
	})
})

describe("SettingsApiClient (/admin/settings)", () => {
	test("GET and PATCH settings", async () => {
		const settings = {
			registrationEnabled: true,
			defaultSeatingLimit: 30,
			maxLoginAttempts: 5,
		}
		const { api, calls } = setup((call) => {
			if (call.method === "GET") return jsonResponse(settings)
			return new Response(null, { status: 200 })
		})
		expect(await api.settings.getSettings()).toEqual(settings)
		await api.settings.updateSettings({ maxLoginAttempts: 3 })
		expect(calls[1].method).toBe("PATCH")
		expect(calls[1].url).toBe(`${BASE}/admin/settings`)
		expect(calls[1].body).toEqual({ maxLoginAttempts: 3 })
	})
})
