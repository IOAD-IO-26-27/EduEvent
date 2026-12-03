import { describe, expect, test } from "bun:test"
import { createApiTransport } from "../_lib/api/http"
import { createSettingsApiClient } from "../_lib/api/settings"
import { readSettingsPatch } from "../settings/form"
import { jsonResponse, mockFetch, type RecordedCall } from "./mockFetch"

const BASE = "http://api.test"
const current = {
	registrationEnabled: true,
	defaultSeatingLimit: 30,
	maxLoginAttempts: 5,
}

function form(registration: string, seats: string, attempts: string) {
	const fields = new FormData()
	fields.set("registrationEnabled", registration)
	fields.set("defaultSeatingLimit", seats)
	fields.set("maxLoginAttempts", attempts)
	return fields
}

function setup(respond: (call: RecordedCall) => Response) {
	const { fetch, calls } = mockFetch(respond)
	const settings = createSettingsApiClient(
		createApiTransport({
			baseUrl: BASE,
			getToken: () => "jwt",
			fetchImpl: fetch,
		}),
	)
	return { settings, calls }
}

describe("system settings", () => {
	test("loads and patches settings with Bearer authentication", async () => {
		const { settings, calls } = setup((call) =>
			call.method === "GET" ? jsonResponse(current) : new Response(null),
		)
		const saved = await settings.getSettings()
		expect(saved).toEqual(current)
		await settings.updateSettings(
			readSettingsPatch(form("false", "45", "8"), saved),
		)
		expect(calls.map((call) => call.method)).toEqual(["GET", "PATCH"])
		for (const call of calls) {
			expect(call.url).toBe(`${BASE}/admin/settings`)
			expect(call.headers.get("Authorization")).toBe("Bearer jwt")
		}
		expect(calls[1].headers.get("Content-Type")).toBe("application/json")
		expect(calls[1].body).toEqual({
			registrationEnabled: false,
			defaultSeatingLimit: 45,
			maxLoginAttempts: 8,
		})
	})

	test("preserves omitted fields and sends only changes", async () => {
		const { settings } = setup(() =>
			jsonResponse({ registrationEnabled: false }),
		)
		const saved = await settings.getSettings()
		expect(readSettingsPatch(form("false", "", ""), saved)).toEqual({})
		expect(readSettingsPatch(form("false", "0", ""), saved)).toEqual({
			defaultSeatingLimit: 0,
		})
		expect(readSettingsPatch(form("", "", "2.5"), {})).toEqual({
			maxLoginAttempts: 2.5,
		})
	})

	test("rejects malformed or cleared existing values", () => {
		expect(() => readSettingsPatch(form("yes", "30", "5"), current)).toThrow()
		expect(() => readSettingsPatch(form("true", "", "5"), current)).toThrow()
		for (const value of ["1e999", "abc"]) {
			expect(() =>
				readSettingsPatch(form("true", "30", value), current),
			).toThrow()
		}
	})

	test("rejects malformed settings and propagates REST failures", async () => {
		const bad = setup(() => jsonResponse({ registrationEnabled: "false" }))
		await expect(bad.settings.getSettings()).rejects.toThrow(TypeError)
		const { settings } = setup(({ method }) =>
			new Response(null, { status: method === "GET" ? 404 : 422 }),
		)
		await expect(settings.getSettings()).rejects.toMatchObject({ status: 404 })
		await expect(
			settings.updateSettings({ maxLoginAttempts: 8 }),
		).rejects.toMatchObject({ status: 422 })
	})
})
