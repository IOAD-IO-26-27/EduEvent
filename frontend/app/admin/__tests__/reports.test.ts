import { describe, expect, test } from "bun:test"
import { readFileSync } from "node:fs"
import { fileURLToPath } from "node:url"
import { createApiTransport } from "../_lib/api/http"
import { createSearchAndReportsApiClient } from "../_lib/api/reports"
import type { SessionTokenProvider } from "../_lib/api/session"
import type { ReportExportFormat, ReportFile } from "../_lib/api/types"
import {
	exportReport,
	loadReport,
	readReportRange,
	safeFilename,
	type FileSaver,
} from "../_lib/reports"
import { jsonResponse, mockFetch, type RecordedCall } from "./mockFetch"

const BASE = "http://api.test"

const REPORT = {
	totalUsers: 10,
	totalEvents: 4,
	totalRegistrations: 30,
	totalAttendances: 25,
}

interface ClientOptions {
	getToken?: SessionTokenProvider
	onUnauthorized?: () => void
}

function client(
	respond: (call: RecordedCall) => Response,
	options: ClientOptions = {},
) {
	const mock = mockFetch(respond)
	const reports = createSearchAndReportsApiClient(
		createApiTransport({
			baseUrl: BASE,
			getToken: options.getToken ?? (() => "jwt"),
			fetchImpl: mock.fetch,
			onUnauthorized: options.onUnauthorized,
		}),
	)
	return { reports, calls: mock.calls }
}

function fileResponse(
	body: BodyInit | null,
	headers: Record<string, string>,
	status = 200,
): Response {
	return new Response(body, { status, headers })
}

function recordingSaver() {
	const saved: ReportFile[] = []
	const save: FileSaver = (file) => {
		saved.push(file)
	}
	return { saved, save }
}

describe("ReportsPage.load (GET /admin/reports with date range)", () => {
	test("empty range sends no date parameters", async () => {
		const { reports, calls } = client(() => jsonResponse(REPORT))
		const state = await loadReport(reports, readReportRange("", ""))
		expect(calls).toHaveLength(1)
		expect(calls[0].url).toBe(`${BASE}/admin/reports`)
		expect(calls[0].headers.get("Authorization")).toBe("Bearer jwt")
		expect(state.status).toBe("ready")
	})

	test("startDate and endDate are sent as whole Unix epoch seconds", async () => {
		// Explicit UTC offsets make the expected instants time-zone independent.
		const start = "2026-01-01T00:00:00Z"
		const end = "2026-02-01T00:00:00Z"
		const startSeconds = 1767225600
		const endSeconds = 1769904000
		const query = readReportRange(start, end)
		expect(query).toEqual({ startDate: startSeconds, endDate: endSeconds })
		const { reports, calls } = client(() => jsonResponse(REPORT))
		await loadReport(reports, query)
		const url = new URL(calls[0].url)
		expect(url.pathname).toBe("/admin/reports")
		expect(url.searchParams.get("startDate")).toBe(String(startSeconds))
		expect(url.searchParams.get("endDate")).toBe(String(endSeconds))
	})

	test("datetime-local input is converted to integer seconds, not milliseconds", () => {
		const local = "2026-03-01T12:30"
		const { startDate } = readReportRange(local, "")
		expect(startDate).toBe(Date.parse(local) / 1000)
		expect(Number.isInteger(startDate)).toBe(true)
		// Sub-second precision is truncated to whole seconds.
		const precise = readReportRange("2026-03-01T12:30:15.999Z", "")
		expect(precise.startDate).toBe(Date.parse("2026-03-01T12:30:15Z") / 1000)
	})

	test("an open-ended range sends only the given bound", async () => {
		const { reports, calls } = client(() => jsonResponse(REPORT))
		await loadReport(reports, readReportRange("2026-03-01T12:00", ""))
		const url = new URL(calls[0].url)
		expect(url.searchParams.has("startDate")).toBe(true)
		expect(url.searchParams.has("endDate")).toBe(false)
	})

	test("an inverted, equal or unparsable range is rejected before any request", () => {
		const cases: [string, string][] = [
			["2026-02-01T00:00", "2026-01-01T00:00"],
			["2026-02-01T00:00", "2026-02-01T00:00"],
			["not-a-date", ""],
		]
		for (const [start, end] of cases) {
			expect(() => readReportRange(start, end)).toThrow()
		}
	})

	test("required counters are shown, optional ones only when present", async () => {
		const { reports } = client(() =>
			jsonResponse({ ...REPORT, publishedEvents: 2 }),
		)
		const state = await loadReport(reports, {})
		if (state.status !== "ready") throw new Error(state.status)
		expect(state.counters.map((c) => c.key)).toEqual([
			"totalUsers",
			"totalEvents",
			"totalRegistrations",
			"totalAttendances",
			"publishedEvents",
		])
	})

	test("empty body, invalid body and HTTP failures map to their states", async () => {
		const empty = client(() => new Response(null, { status: 204 }))
		expect((await loadReport(empty.reports, {})).status).toBe("empty")

		const invalid = client(() => jsonResponse({ totalUsers: 1 }))
		expect(await loadReport(invalid.reports, {})).toMatchObject({
			status: "error",
			kind: "invalid",
		})

		const failed = client(() => new Response(null, { status: 500 }))
		expect(await loadReport(failed.reports, {})).toMatchObject({
			status: "error",
			kind: "http",
		})
	})

	test("401 publishes session expiry", async () => {
		let expired = 0
		const { reports } = client(() => new Response(null, { status: 401 }), {
			onUnauthorized: () => (expired += 1),
		})
		const state = await loadReport(reports, {})
		expect(expired).toBe(1)
		expect(state).toMatchObject({ status: "error", kind: "unauthorized" })
	})

	test("a superseded range rejects with AbortError instead of a stale state", async () => {
		const controller = new AbortController()
		const { reports } = client(() => {
			controller.abort()
			return jsonResponse(REPORT)
		})
		await expect(
			loadReport(reports, {}, controller.signal),
		).rejects.toMatchObject({ name: "AbortError" })
	})
})

describe("ReportsPage.exportReport (GET /admin/reports/export)", () => {
	test("CSV: authorized binary download saved under the server filename", async () => {
		const { reports, calls } = client(() =>
			fileResponse("a;b\n1;2\n", {
				"Content-Type": "text/csv; charset=utf-8",
				"Content-Disposition": 'attachment; filename="raport-2026.csv"',
			}),
		)
		const { saved, save } = recordingSaver()
		const result = await exportReport(reports, "csv", save)
		expect(calls).toHaveLength(1)
		expect(calls[0].url).toBe(`${BASE}/admin/reports/export?format=csv`)
		expect(calls[0].headers.get("Authorization")).toBe("Bearer jwt")
		expect(calls[0].headers.get("Accept")).toBe("text/csv")
		expect(result).toEqual({ status: "success", filename: "raport-2026.csv" })
		expect(saved).toHaveLength(1)
		expect(saved[0].filename).toBe("raport-2026.csv")
		expect(await saved[0].blob.text()).toBe("a;b\n1;2\n")
	})

	test("PDF: binary bytes are preserved and a default filename is used", async () => {
		const bytes = Uint8Array.of(0x25, 0x50, 0x44, 0x46, 0x2d, 0x00, 0xff)
		const { reports, calls } = client(() =>
			fileResponse(bytes, { "Content-Type": "application/pdf" }),
		)
		const { saved, save } = recordingSaver()
		const result = await exportReport(reports, "pdf", save)
		expect(calls[0].url).toBe(`${BASE}/admin/reports/export?format=pdf`)
		expect(calls[0].headers.get("Accept")).toBe("application/pdf")
		expect(result).toEqual({
			status: "success",
			filename: "eduevent-raport.pdf",
		})
		const stored = new Uint8Array(await saved[0].blob.arrayBuffer())
		expect(Array.from(stored)).toEqual(Array.from(bytes))
	})

	test("export never sends the on-screen date range (contract defines only format)", async () => {
		const { reports, calls } = client(() =>
			fileResponse("x", { "Content-Type": "text/csv" }),
		)
		await exportReport(reports, "csv", recordingSaver().save)
		const url = new URL(calls[0].url)
		expect([...url.searchParams.keys()]).toEqual(["format"])
	})

	test("no request and no file without a shared session", async () => {
		const { reports, calls } = client(() => fileResponse("x", {}), {
			getToken: () => null,
		})
		const { saved, save } = recordingSaver()
		const result = await exportReport(reports, "csv", save)
		expect(calls).toHaveLength(0)
		expect(saved).toHaveLength(0)
		expect(result).toMatchObject({ status: "error", kind: "no_session" })
	})

	test("HTTP, 401 and network failures are reported and nothing is saved", async () => {
		const cases: [() => Response, string][] = [
			[() => new Response(null, { status: 500 }), "http"],
			[() => new Response(null, { status: 403 }), "forbidden"],
			[() => new Response(null, { status: 401 }), "unauthorized"],
			[
				() => {
					throw new TypeError("offline")
				},
				"network",
			],
		]
		for (const [respond, kind] of cases) {
			let expired = 0
			const { reports } = client(respond, {
				onUnauthorized: () => (expired += 1),
			})
			const { saved, save } = recordingSaver()
			const result = await exportReport(reports, "pdf", save)
			expect(result).toMatchObject({ status: "error", kind })
			expect(saved).toHaveLength(0)
			expect(expired).toBe(kind === "unauthorized" ? 1 : 0)
		}
	})

	test("a JSON/HTML or empty 200 body is not saved as a report file", async () => {
		const bodies: [BodyInit | null, string][] = [
			['{"detail":"x"}', "application/json"],
			["<html></html>", "text/html; charset=utf-8"],
			[null, "text/csv"],
		]
		for (const [body, type] of bodies) {
			const { reports } = client(() =>
				fileResponse(body, { "Content-Type": type }),
			)
			const { saved, save } = recordingSaver()
			const result = await exportReport(reports, "csv", save)
			expect(result).toMatchObject({ status: "error", kind: "invalid" })
			expect(saved).toHaveLength(0)
		}
	})

	test("a response of another format than requested is not saved", async () => {
		const cases: [ReportExportFormat, () => Response][] = [
			// PDF requested, CSV / plain text returned.
			["pdf", () => fileResponse("a;b\n", { "Content-Type": "text/csv" })],
			[
				"pdf",
				() => fileResponse("hello", { "Content-Type": "text/plain" }),
			],
			// CSV requested, PDF returned.
			[
				"csv",
				() =>
					fileResponse(Uint8Array.of(0x25, 0x50, 0x44, 0x46), {
						"Content-Type": "application/pdf",
					}),
			],
			// Missing Content-Type: the requested type is not assumed.
			["pdf", () => new Response(Uint8Array.of(0x25, 0x50, 0x44, 0x46))],
		]
		for (const [format, respond] of cases) {
			const { reports } = client(respond)
			const { saved, save } = recordingSaver()
			const result = await exportReport(reports, format, save)
			expect(result).toMatchObject({ status: "error", kind: "invalid" })
			expect(saved).toHaveLength(0)
		}
	})

	test("the client keeps the actual response type when the header is absent", async () => {
		const { reports } = client(
			() => new Response(Uint8Array.of(0x25, 0x50, 0x44, 0x46)),
		)
		const file = await reports.exportSystemReport("pdf")
		expect(file.contentType).not.toBe("application/pdf")
	})

	test("media type matching ignores case and parameters", async () => {
		const { reports } = client(() =>
			fileResponse("a;b\n", { "Content-Type": "Text/CSV; charset=UTF-8" }),
		)
		const { saved, save } = recordingSaver()
		const result = await exportReport(reports, "csv", save)
		expect(result).toMatchObject({ status: "success" })
		expect(saved).toHaveLength(1)
	})

	test("a failing save is reported instead of success", async () => {
		const { reports } = client(() =>
			fileResponse("x", { "Content-Type": "text/csv" }),
		)
		const result = await exportReport(reports, "csv", () => {
			throw new Error("blocked")
		})
		expect(result).toMatchObject({ status: "error", kind: "unknown" })
	})

	test("an aborted export rejects with AbortError and saves nothing", async () => {
		const controller = new AbortController()
		const { reports } = client(() => {
			controller.abort()
			return fileResponse("x", { "Content-Type": "text/csv" })
		})
		const { saved, save } = recordingSaver()
		await expect(
			exportReport(reports, "csv", save, controller.signal),
		).rejects.toMatchObject({ name: "AbortError" })
		expect(saved).toHaveLength(0)
	})

	test("server filenames cannot introduce paths or control characters", () => {
		expect(safeFilename("../../etc/raport.csv", "csv")).toBe("_.._etc_raport.csv")
		expect(safeFilename("a\\b\u0000.pdf", "pdf")).toBe("a_b.pdf")
		expect(safeFilename("  ", "pdf")).toBe("eduevent-raport.pdf")
		expect(safeFilename("...", "csv")).toBe("eduevent-raport.csv")
	})
})

describe("ReportsPage view wiring", () => {
	const read = (path: string) =>
		readFileSync(fileURLToPath(new URL(path, import.meta.url)), "utf8")
	const view = read("../reports/ReportsView.tsx")

	test("the route renders the reports view", () => {
		expect(read("../reports/page.tsx")).toContain("<ReportsView />")
	})

	test("uses the production M6 client and the browser file saver", () => {
		expect(view).toContain("adminApi.reports")
		expect(view).toContain("saveWithBrowser")
		expect(view).not.toContain("mockFetch")
	})

	test("counters reuse the shared renderer instead of a local copy", () => {
		const dashboard = read("../_components/DashboardMetrics.tsx")
		for (const source of [view, dashboard]) {
			expect(source).toContain("<ReportCounters")
			expect(source).toContain("useLiveRegionArmed()")
			expect(source).not.toContain("metricSkeleton")
			expect(source).not.toContain("formatCount(")
		}
		// Page-specific copy stays with each page.
		expect(dashboard).toContain("System nie zawiera jeszcze żadnych danych.")
		expect(view).toContain("Brak aktywności w wybranym okresie.")
	})

	test("export buttons are single-flight with a loading label", () => {
		expect(view).toContain("exportPending.current")
		expect(view).toContain("disabled={exporting !== null}")
		expect(view).toContain("Generowanie")
	})
})
