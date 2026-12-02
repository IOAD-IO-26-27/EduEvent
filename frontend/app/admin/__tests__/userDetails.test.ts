import { describe, expect, test } from "bun:test"
import { readFileSync } from "node:fs"
import { fileURLToPath } from "node:url"
import { createAccountsApiClient } from "../_lib/api/accounts"
import { createApiTransport } from "../_lib/api/http"
import type { SessionTokenProvider } from "../_lib/api/session"
import { userEditPath } from "../_lib/routes"
import {
	addPermission,
	createUserEditActions,
	loadUserDetails,
	parseUserId,
	PERMISSIONS_UNAVAILABLE,
	permissionsKnown,
	removePermission,
	samePermissions,
	submitConfirmation,
	toAccountView,
	type AccountView,
	type ActionOutcome,
	type DetailsState,
	type PendingAction,
} from "../_lib/userDetails"
import { jsonResponse, mockFetch, type RecordedCall } from "./mockFetch"

const BASE = "http://api.test"

function accountsClient(
	respond: (call: RecordedCall) => Response | Promise<Response>,
	getToken: SessionTokenProvider = () => "jwt",
) {
	const mock = mockFetch(respond)
	const transport = createApiTransport({
		baseUrl: BASE,
		getToken,
		fetchImpl: mock.fetch,
	})
	return { accounts: createAccountsApiClient(transport), calls: mock.calls }
}

const routes = (calls: RecordedCall[]) =>
	calls.map((call) => `${call.method} ${call.url.replace(BASE, "")}`)

function details(overrides: Record<string, unknown> = {}) {
	return {
		user: { id: 15, email: "ala@example.test", username: "ala" },
		allowLogin: false,
		permissions: ["user"],
		groups: [3],
		...overrides,
	}
}

function ready(state: DetailsState) {
	if (state.status !== "ready") throw new Error(`state: ${state.status}`)
	return state
}

const ACCOUNT: AccountView = {
	id: 15,
	username: "ala",
	email: "ala@example.test",
	allowLogin: false,
	permissions: ["user"],
	groups: [3],
}

describe("UserEditPage.load (GET /admin/user/{id}, /logins)", () => {
	test("reads details first, then the login history, each with Bearer", async () => {
		const logins = [{ method: "password", timestamp: 1700, success: true }]
		const { accounts, calls } = accountsClient((call) =>
			jsonResponse(call.url.endsWith("/logins") ? logins : details()),
		)
		const state = ready(await loadUserDetails(accounts, 15))
		expect(routes(calls)).toEqual([
			"GET /admin/user/15",
			"GET /admin/user/15/logins",
		])
		for (const call of calls) {
			expect(call.headers.get("Authorization")).toBe("Bearer jwt")
		}
		expect(state.account).toEqual({
			...ACCOUNT,
			name: undefined,
			surname: undefined,
			createTimestamp: undefined,
		})
		expect(state.logins).toEqual(logins)
	})

	test("a missing account (404) stops dependent requests", async () => {
		const { accounts, calls } = accountsClient(
			() => new Response(null, { status: 404 }),
		)
		const state = await loadUserDetails(accounts, 15)
		expect(state.status).toBe("missing")
		expect(routes(calls)).toEqual(["GET /admin/user/15"])
	})

	test("other detail failures are errors and also skip the history", async () => {
		for (const status of [500, 403]) {
			const { accounts, calls } = accountsClient(
				() => new Response(null, { status }),
			)
			expect((await loadUserDetails(accounts, 15)).status).toBe("error")
			expect(calls).toHaveLength(1)
		}
	})

	test("details for another or a non-numeric ID are rejected, not shown", async () => {
		const bodies = [
			details({ user: { id: 16, email: "x", username: "x" } }),
			details({ user: { id: "15", email: "x", username: "x" } }),
			details({ user: undefined }),
			details({ permissions: "admin" }),
			[],
		]
		for (const body of bodies) {
			const { accounts, calls } = accountsClient(() => jsonResponse(body))
			expect((await loadUserDetails(accounts, 15)).status).toBe("error")
			expect(calls).toHaveLength(1)
		}
	})

	test("a failed or malformed login history keeps the account visible", async () => {
		const failures: ((call: RecordedCall) => Response)[] = [
			(call) =>
				call.url.endsWith("/logins")
					? new Response(null, { status: 500 })
					: jsonResponse(details()),
			(call) => jsonResponse(call.url.endsWith("/logins") ? {} : details()),
		]
		for (const respond of failures) {
			const { accounts } = accountsClient(respond)
			const state = ready(await loadUserDetails(accounts, 15))
			expect(state.account.id).toBe(15)
			expect(state.logins).toBeNull()
			expect(typeof state.loginsError).toBe("string")
		}
	})

	test("no request is sent without a shared session", async () => {
		const { accounts, calls } = accountsClient(
			() => jsonResponse(details()),
			() => null,
		)
		expect((await loadUserDetails(accounts, 15)).status).toBe("error")
		expect(calls).toHaveLength(0)
	})

	test("route IDs accept every numeric ID the users list links to", () => {
		for (const id of [15, 0, -15, 1.5, -0.25, 1e21, 2 ** 60]) {
			const segment = userEditPath(id).split("/").pop() ?? ""
			// Both the encoded link segment and its decoded form are accepted.
			expect(parseUserId(segment)).toBe(id)
			expect(parseUserId(decodeURIComponent(segment))).toBe(id)
		}
		const invalid = ["", " ", "abc", "01", "+3", "1e3", "15 ", "0x1f", "NaN"]
		for (const raw of invalid) expect(parseUserId(raw)).toBeNull()
		expect(parseUserId("Infinity")).toBeNull()
		expect(parseUserId("%E0%A4%A")).toBeNull()
	})

	test("a negative ID is requested and must match the returned numeric id", async () => {
		const id = parseUserId("-15")
		if (id === null) throw new Error("rejected")
		const user = { id: -15, email: "neg@example.test", username: "neg" }
		const { accounts, calls } = accountsClient((call) =>
			jsonResponse(call.url.endsWith("/logins") ? [] : details({ user })),
		)
		const state = ready(await loadUserDetails(accounts, id))
		expect(routes(calls)).toEqual([
			"GET /admin/user/-15",
			"GET /admin/user/-15/logins",
		])
		expect(state.account.id).toBe(-15)
		const other = { ...user, id: 15 }
		const mismatch = accountsClient(() =>
			jsonResponse(details({ user: other })),
		)
		expect((await loadUserDetails(mismatch.accounts, id)).status).toBe("error")
	})

	test("optional detail fields may be absent", () => {
		const view = toAccountView(
			{ user: { id: 7, email: "b@example.test", username: "b" } },
			7,
		)
		expect(view?.email).toBe("b@example.test")
		expect(view?.allowLogin).toBeUndefined()
		expect(view?.permissions).toBeUndefined()
	})

	test("UserSchema's required email must be a string", async () => {
		for (const email of [undefined, null, 5]) {
			const user = { id: 15, email, username: "ala" }
			expect(toAccountView({ user }, 15)).toBeNull()
			const { accounts, calls } = accountsClient(() =>
				jsonResponse(details({ user })),
			)
			expect((await loadUserDetails(accounts, 15)).status).toBe("error")
			expect(calls).toHaveLength(1)
		}
	})
})

describe("lock / unlock login (PATCH allowLogin)", () => {
	test("cancel sends no request", async () => {
		const { accounts, calls } = accountsClient(() => jsonResponse(details()))
		const actions = createUserEditActions(accounts)
		expect(actions.request({ kind: "unlock" })).toBe(true)
		expect(actions.cancel()).toBe(true)
		expect(await actions.confirm(ACCOUNT)).toBeNull()
		expect(calls).toHaveLength(0)
	})

	test("unlock: PATCH, refetch, then history; success only after the refetch confirms", async () => {
		const logins = [{ method: "password", timestamp: 1800, success: true }]
		const { accounts, calls } = accountsClient((call) =>
			call.method === "PATCH"
				? new Response(null, { status: 200 })
				: jsonResponse(
						call.url.endsWith("/logins")
							? logins
							: details({ allowLogin: true }),
					),
		)
		const actions = createUserEditActions(accounts)
		actions.request({ kind: "unlock" })
		const outcome = await actions.confirm(ACCOUNT)
		expect(routes(calls)).toEqual([
			"PATCH /admin/user/15",
			"GET /admin/user/15",
			"GET /admin/user/15/logins",
		])
		expect(calls[0].body).toEqual({ allowLogin: true })
		if (outcome?.status !== "confirmed") throw new Error("not confirmed")
		expect(outcome.message).toBe("Konto odblokowane.")
		expect(outcome.account?.allowLogin).toBe(true)
		expect(outcome.history).toEqual({ logins })
		expect(actions.pending).toBeNull()
	})

	test("unlock: a failed history refresh keeps the verified success and its own error", async () => {
		const { accounts } = accountsClient((call) => {
			if (call.method === "PATCH") return new Response(null, { status: 200 })
			return call.url.endsWith("/logins")
				? new Response(null, { status: 500 })
				: jsonResponse(details({ allowLogin: true }))
		})
		const actions = createUserEditActions(accounts)
		actions.request({ kind: "unlock" })
		const outcome = await actions.confirm(ACCOUNT)
		if (outcome?.status !== "confirmed") throw new Error("not confirmed")
		expect(outcome.history?.logins).toBeNull()
		expect(typeof outcome.history?.loginsError).toBe("string")
	})

	test("unlock: no history request until the refetch shows the flag", async () => {
		const { accounts, calls } = accountsClient((call) =>
			call.method === "PATCH"
				? new Response(null, { status: 200 })
				: jsonResponse(details({ allowLogin: false })),
		)
		const actions = createUserEditActions(accounts)
		actions.request({ kind: "unlock" })
		expect((await actions.confirm(ACCOUNT))?.status).toBe("rejected")
		expect(calls.some((call) => call.url.endsWith("/logins"))).toBe(false)
	})

	test("lock sends allowLogin false", async () => {
		const { accounts, calls } = accountsClient((call) =>
			call.method === "PATCH"
				? new Response(null, { status: 200 })
				: jsonResponse(details({ allowLogin: false })),
		)
		const actions = createUserEditActions(accounts)
		actions.request({ kind: "lock" })
		const outcome = await actions.confirm({ ...ACCOUNT, allowLogin: true })
		expect(calls[0].body).toEqual({ allowLogin: false })
		expect(outcome?.status).toBe("confirmed")
	})

	test("a PATCH 404 reports the account as missing without a refetch", async () => {
		const kinds: PendingAction[] = [
			{ kind: "lock" },
			{ kind: "unlock" },
			{ kind: "permissions", permissions: ["x"] },
		]
		for (const action of kinds) {
			const { accounts, calls } = accountsClient(
				() => new Response(null, { status: 404 }),
			)
			const actions = createUserEditActions(accounts)
			actions.request(action)
			const outcome = await actions.confirm(ACCOUNT)
			expect(outcome?.status).toBe("missing")
			expect(routes(calls)).toEqual(["PATCH /admin/user/15"])
		}
	})

	test("a repeated submit sends a single PATCH", async () => {
		let release: () => void = () => {}
		const gate = new Promise<void>((resolve) => (release = resolve))
		const { accounts, calls } = accountsClient(async (call) => {
			if (call.method === "PATCH") {
				await gate
				return new Response(null, { status: 200 })
			}
			return jsonResponse(details({ allowLogin: true }))
		})
		const actions = createUserEditActions(accounts)
		actions.request({ kind: "unlock" })
		const first = actions.confirm(ACCOUNT)
		expect(actions.busy).toBe(true)
		expect(await actions.confirm(ACCOUNT)).toBeNull()
		expect(actions.request({ kind: "lock" })).toBe(false)
		expect(actions.cancel()).toBe(false)
		release()
		expect((await first)?.status).toBe("confirmed")
		expect(calls.filter((call) => call.method === "PATCH")).toHaveLength(1)
		expect(actions.busy).toBe(false)
	})

	test("view submit handler: re-entry changes no UI; busy until the original settles", async () => {
		let release: () => void = () => {}
		const gate = new Promise<void>((resolve) => (release = resolve))
		const { accounts, calls } = accountsClient(async (call) => {
			if (call.method === "PATCH") {
				await gate
				return new Response(null, { status: 200 })
			}
			return jsonResponse(
				call.url.endsWith("/logins") ? [] : details({ allowLogin: true }),
			)
		})
		const actions = createUserEditActions(accounts)
		const events: string[] = []
		const settled: ActionOutcome[] = []
		const ui = {
			onStart: () => events.push("start"),
			onSettled: (outcome: ActionOutcome) => {
				events.push("settled")
				settled.push(outcome)
			},
		}
		actions.request({ kind: "unlock" })
		const first = submitConfirmation(actions, ACCOUNT, ui)
		expect(first).not.toBeNull()
		expect(events).toEqual(["start"])

		// Repeated submits while the PATCH is pending: rejected before any UI
		// change, so the dialog is neither closed nor marked idle.
		expect(submitConfirmation(actions, ACCOUNT, ui)).toBeNull()
		expect(submitConfirmation(actions, ACCOUNT, ui)).toBeNull()
		await Promise.resolve()
		expect(events).toEqual(["start"])
		expect(actions.busy).toBe(true)

		release()
		await first
		expect(events).toEqual(["start", "settled"])
		expect(settled[0].status).toBe("confirmed")
		expect(calls.filter((call) => call.method === "PATCH")).toHaveLength(1)
		expect(actions.busy).toBe(false)
		// Nothing pending afterwards: a late submit is ignored as well.
		expect(submitConfirmation(actions, ACCOUNT, ui)).toBeNull()
	})

	test("the view routes its submit through the re-entry guard", () => {
		const view = readFileSync(
			fileURLToPath(
				new URL("../manage/users/[id]/UserDetails.tsx", import.meta.url),
			),
			"utf8",
		)
		expect(view).toContain("submitConfirmation(actions.current")
		expect(view).not.toContain("actions.current.confirm(")
	})

	test("a PATCH failure reports an error, skips the refetch and keeps the view", async () => {
		const { accounts, calls } = accountsClient(
			() => new Response(null, { status: 500 }),
		)
		const actions = createUserEditActions(accounts)
		actions.request({ kind: "unlock" })
		const outcome = await actions.confirm(ACCOUNT)
		expect(outcome?.status).toBe("rejected")
		expect(outcome?.message.startsWith("Nie udało się odblokować konta.")).toBe(
			true,
		)
		expect(outcome?.status === "rejected" && outcome.account).toBeUndefined()
		expect(calls).toHaveLength(1)
	})

	test("a refetch that does not show the change is not reported as success", async () => {
		const { accounts } = accountsClient((call) =>
			call.method === "PATCH"
				? new Response(null, { status: 200 })
				: jsonResponse(details({ allowLogin: false })),
		)
		const actions = createUserEditActions(accounts)
		actions.request({ kind: "unlock" })
		const outcome = await actions.confirm(ACCOUNT)
		expect(outcome?.status).toBe("rejected")
		expect(outcome?.status === "rejected" && outcome.account?.allowLogin).toBe(
			false,
		)
	})

	test("a failed refetch after PATCH asks for a reload instead of success", async () => {
		const { accounts } = accountsClient((call) =>
			call.method === "PATCH"
				? new Response(null, { status: 200 })
				: new Response(null, { status: 503 }),
		)
		const actions = createUserEditActions(accounts)
		actions.request({ kind: "unlock" })
		expect((await actions.confirm(ACCOUNT))?.status).toBe("stale")
	})
})

describe("permissions (PATCH permissions)", () => {
	test("editor keeps values verbatim; rejects blank and duplicate additions", () => {
		const existing = ["reports,export", " padded ", "line\nbreak"]
		const added = addPermission(existing, "editor")
		expect(added).toEqual({ ok: true, list: [...existing, "editor"] })
		expect(addPermission(existing, "  ").ok).toBe(false)
		expect(addPermission(existing, " padded ").ok).toBe(false)
		expect(addPermission(existing, "padded")).toEqual({
			ok: true,
			list: [...existing, "padded"],
		})
		expect(removePermission(existing, 1)).toEqual([
			"reports,export",
			"line\nbreak",
		])
		expect(samePermissions(["a", "b"], ["b", "a"])).toBe(true)
		expect(samePermissions([], [])).toBe(true)
		expect(samePermissions([], undefined)).toBe(false)
		expect(samePermissions(["a"], ["a", "b"])).toBe(false)
		expect(samePermissions(["a,b"], ["a", "b"])).toBe(false)
		expect(samePermissions(["a", "a", "b"], ["a", "b", "a"])).toBe(true)
		expect(samePermissions(["a"], ["a", "a"])).toBe(false)
		expect(samePermissions(["a", "a"], ["a", "b"])).toBe(false)
	})

	test("removing one of two identical entries is not confirmed while both remain", async () => {
		const existing = ["reports", "reports", "admin"]
		const edited = removePermission(existing, 1)
		const { accounts, calls } = accountsClient((call) =>
			call.method === "PATCH"
				? new Response(null, { status: 200 })
				: jsonResponse(details({ permissions: existing })),
		)
		const actions = createUserEditActions(accounts)
		actions.request({ kind: "permissions", permissions: edited })
		const outcome = await actions.confirm({ ...ACCOUNT, permissions: existing })
		expect(calls[0].body).toEqual({ permissions: ["reports", "admin"] })
		expect(outcome?.status).toBe("rejected")
		expect(
			outcome?.status === "rejected" && outcome.account?.permissions,
		).toEqual(existing)
	})

	test("the same removal is confirmed once the refetch returns one entry", async () => {
		const { accounts } = accountsClient((call) =>
			call.method === "PATCH"
				? new Response(null, { status: 200 })
				: jsonResponse(details({ permissions: ["admin", "reports"] })),
		)
		const actions = createUserEditActions(accounts)
		actions.request({ kind: "permissions", permissions: ["reports", "admin"] })
		expect((await actions.confirm(ACCOUNT))?.status).toBe("confirmed")
	})

	test("clearing permissions needs an explicit empty array in the refetch", async () => {
		for (const permissions of [undefined, null]) {
			const { accounts, calls } = accountsClient((call) =>
				call.method === "PATCH"
					? new Response(null, { status: 200 })
					: jsonResponse(details({ permissions })),
			)
			const actions = createUserEditActions(accounts)
			actions.request({ kind: "permissions", permissions: [] })
			expect((await actions.confirm(ACCOUNT))?.status).toBe("rejected")
			expect(calls[0].body).toEqual({ permissions: [] })
		}
		const { accounts } = accountsClient((call) =>
			call.method === "PATCH"
				? new Response(null, { status: 200 })
				: jsonResponse(details({ permissions: [] })),
		)
		const actions = createUserEditActions(accounts)
		actions.request({ kind: "permissions", permissions: [] })
		expect((await actions.confirm(ACCOUNT))?.status).toBe("confirmed")
	})

	test("round trip: adding a permission sends untouched values exactly", async () => {
		const existing = ["reports,export", " padded "]
		const added = addPermission(existing, "editor")
		if (!added.ok) throw new Error(added.error)
		const { accounts, calls } = accountsClient((call) =>
			call.method === "PATCH"
				? new Response(null, { status: 200 })
				: jsonResponse(details({ permissions: added.list })),
		)
		const actions = createUserEditActions(accounts)
		actions.request({ kind: "permissions", permissions: added.list })
		const outcome = await actions.confirm({ ...ACCOUNT, permissions: existing })
		expect(calls[0].body).toEqual({
			permissions: ["reports,export", " padded ", "editor"],
		})
		expect(outcome?.status).toBe("confirmed")
		expect(
			outcome?.status === "confirmed" && outcome.account?.permissions,
		).toEqual(["reports,export", " padded ", "editor"])
	})

	test("a refetch with split or trimmed values is not confirmed", async () => {
		const { accounts } = accountsClient((call) =>
			call.method === "PATCH"
				? new Response(null, { status: 200 })
				: jsonResponse(
						details({ permissions: ["reports", "export", "padded"] }),
					),
		)
		const actions = createUserEditActions(accounts)
		actions.request({
			kind: "permissions",
			permissions: ["reports,export", " padded "],
		})
		expect((await actions.confirm(ACCOUNT))?.status).toBe("rejected")
	})

	test("saves via PATCH and confirms against the refetched permissions", async () => {
		const { accounts, calls } = accountsClient((call) =>
			call.method === "PATCH"
				? new Response(null, { status: 200 })
				: jsonResponse(details({ permissions: ["reports", "admin"] })),
		)
		const actions = createUserEditActions(accounts)
		actions.request({ kind: "permissions", permissions: ["admin", "reports"] })
		const outcome = await actions.confirm(ACCOUNT)
		expect(calls[0].method).toBe("PATCH")
		expect(calls[0].body).toEqual({ permissions: ["admin", "reports"] })
		expect(outcome?.status).toBe("confirmed")
	})
})

describe("permissions baseline: unavailable vs explicitly empty", () => {
	const UNKNOWN: AccountView = { ...ACCOUNT, permissions: undefined }

	test("an omitted list is unavailable; an explicit empty array is known", () => {
		const omitted = toAccountView(details({ permissions: undefined }), 15)
		const nulled = toAccountView(details({ permissions: null }), 15)
		const empty = toAccountView(details({ permissions: [] }), 15)
		if (!omitted || !nulled || !empty) throw new Error("view")
		expect(omitted.permissions).toBeUndefined()
		expect(permissionsKnown(omitted)).toBe(false)
		expect(permissionsKnown(nulled)).toBe(false)
		expect(empty.permissions).toEqual([])
		expect(permissionsKnown(empty)).toBe(true)
	})

	test("no PATCH is sent while the current permissions are unavailable", async () => {
		const { accounts, calls } = accountsClient(() =>
			jsonResponse(details({ permissions: ["added"] })),
		)
		const actions = createUserEditActions(accounts)
		actions.request({ kind: "permissions", permissions: ["added"] })
		const outcome = await actions.confirm(UNKNOWN)
		expect(calls).toHaveLength(0)
		expect(outcome).toEqual({
			status: "rejected",
			message: PERMISSIONS_UNAVAILABLE,
		})
		expect(actions.busy).toBe(false)
		expect(actions.pending).toBeNull()
	})

	test("an explicit empty baseline can be edited and is confirmed", async () => {
		const added = addPermission([], "editor")
		if (!added.ok) throw new Error(added.error)
		const { accounts, calls } = accountsClient((call) =>
			call.method === "PATCH"
				? new Response(null, { status: 200 })
				: jsonResponse(details({ permissions: ["editor"] })),
		)
		const actions = createUserEditActions(accounts)
		actions.request({ kind: "permissions", permissions: added.list })
		const outcome = await actions.confirm({ ...ACCOUNT, permissions: [] })
		expect(routes(calls)).toEqual([
			"PATCH /admin/user/15",
			"GET /admin/user/15",
		])
		expect(calls[0].body).toEqual({ permissions: ["editor"] })
		expect(outcome?.status).toBe("confirmed")
	})

	test("a PATCH refetch that omits permissions locks the editor again", async () => {
		const { accounts, calls } = accountsClient((call) =>
			call.method === "PATCH"
				? new Response(null, { status: 200 })
				: jsonResponse(details({ permissions: undefined })),
		)
		const actions = createUserEditActions(accounts)
		actions.request({ kind: "permissions", permissions: ["user", "editor"] })
		const outcome = await actions.confirm(ACCOUNT)
		expect(outcome?.status).toBe("rejected")
		const account = outcome?.status === "rejected" ? outcome.account : undefined
		if (!account) throw new Error("refetched account")
		expect(account.permissions).toBeUndefined()
		expect(permissionsKnown(account)).toBe(false)

		actions.request({ kind: "permissions", permissions: ["editor"] })
		const retry = await actions.confirm(account)
		expect(retry?.status).toBe("rejected")
		expect(calls.filter((call) => call.method === "PATCH")).toHaveLength(1)
	})

	test("a lock refetch that omits permissions also locks the editor", async () => {
		const { accounts } = accountsClient((call) =>
			call.method === "PATCH"
				? new Response(null, { status: 200 })
				: jsonResponse(details({ allowLogin: false, permissions: undefined })),
		)
		const actions = createUserEditActions(accounts)
		actions.request({ kind: "lock" })
		const outcome = await actions.confirm({ ...ACCOUNT, allowLogin: true })
		expect(outcome?.status).toBe("confirmed")
		const account =
			outcome?.status === "confirmed" ? outcome.account : undefined
		if (!account) throw new Error("refetched account")
		expect(permissionsKnown(account)).toBe(false)
	})

	test("the view renders the editor only for a known list", () => {
		const view = readFileSync(
			fileURLToPath(
				new URL("../manage/users/[id]/UserDetails.tsx", import.meta.url),
			),
			"utf8",
		)
		expect(view).toContain("permissionsKnown(state.account) ? (")
		expect(view).toContain(
			"<PermissionsUnavailable busy={busy} onRetry={onRetry} />",
		)
		expect(view).toContain("{PERMISSIONS_UNAVAILABLE}")
		expect(view).not.toContain("current ?? []")
		expect(view).not.toContain("permissions ?? []")
	})
})

describe("single-account deactivation (DELETE /admin/user)", () => {
	test("sends the numeric user.id as a one-element array and confirms it", async () => {
		const { accounts, calls } = accountsClient(() => jsonResponse([15]))
		const actions = createUserEditActions(accounts)
		actions.request({ kind: "deactivate" })
		const outcome = await actions.confirm(ACCOUNT)
		expect(routes(calls)).toEqual(["DELETE /admin/user"])
		expect(calls[0].body).toEqual([15])
		expect(calls[0].headers.get("Authorization")).toBe("Bearer jwt")
		expect(outcome?.status).toBe("confirmed")
	})

	test("success requires the ID in the numeric response", async () => {
		for (const result of [[], [16], ["15"]]) {
			const { accounts } = accountsClient(() => jsonResponse(result))
			const actions = createUserEditActions(accounts)
			actions.request({ kind: "deactivate" })
			expect((await actions.confirm(ACCOUNT))?.status).toBe("rejected")
		}
	})

	test("cancelled deactivation sends nothing", async () => {
		const { accounts, calls } = accountsClient(() => jsonResponse([15]))
		const actions = createUserEditActions(accounts)
		actions.request({ kind: "deactivate" })
		actions.cancel()
		expect(await actions.confirm(ACCOUNT)).toBeNull()
		expect(calls).toHaveLength(0)
	})
})

describe("UserEditPage wiring", () => {
	const read = (path: string) =>
		readFileSync(fileURLToPath(new URL(path, import.meta.url)), "utf8")

	test("the route renders the client details with the raw route segment", () => {
		const page = read("../manage/users/[id]/page.tsx")
		expect(page).toContain("<UserDetails rawId={userId} />")
	})

	test("the view uses the production REST clients, not test doubles", () => {
		const view = read("../manage/users/[id]/UserDetails.tsx")
		expect(view).toContain("adminApi.accounts")
		expect(view).not.toContain("mockFetch")
		expect(view).toContain('role="alert"')
	})
})
