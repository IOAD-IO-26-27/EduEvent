import type { AccountsApiClient } from "./api/accounts"
import { isApiError } from "./api/http"
import type { LoginEntryDto, UserAccount } from "./api/types"

/**
 * `UserEditPage` logic (Issue #1 section 5; deck slides 9, 11, 12, 15).
 * Kept free of React so the request order, the missing-account break, the
 * confirmation step and the refetch-before-success rule are unit-testable.
 */

/** Account view of the details page: deck slide 11 `UserAccount` plus groups. */
export interface AccountView extends UserAccount {
	groups?: number[]
}

/**
 * Account IDs are JSON numbers (architects' M1-USER-ID decision), with no
 * sign or integer restriction in the contract. The users list links with
 * `String(userId)`, so the route segment is accepted exactly when it is the
 * canonical JavaScript string of a finite number (e.g. `15`, `-15`, `1.5`,
 * `1e+21`). Anything else cannot match a numeric account and sends no request.
 */
export function parseUserId(raw: string): number | null {
	let segment = raw
	if (segment.includes("%")) {
		try {
			segment = decodeURIComponent(segment)
		} catch {
			return null
		}
	}
	if (segment.trim() === "") return null
	const id = Number(segment)
	return Number.isFinite(id) && String(id) === segment ? id : null
}

function isRecord(value: unknown): value is Record<string, unknown> {
	return typeof value === "object" && value !== null && !Array.isArray(value)
}

const optional = <T>(value: unknown, check: (v: unknown) => v is T) =>
	value === undefined || value === null || check(value)

const isString = (v: unknown): v is string => typeof v === "string"
const isNumber = (v: unknown): v is number =>
	typeof v === "number" && Number.isFinite(v)
const isBoolean = (v: unknown): v is boolean => typeof v === "boolean"
const isStringArray = (v: unknown): v is string[] =>
	Array.isArray(v) && v.every(isString)
const isNumberArray = (v: unknown): v is number[] =>
	Array.isArray(v) && v.every(isNumber)

const orUndefined = <T>(value: T | null | undefined): T | undefined =>
	value ?? undefined

/**
 * Maps a `GET /admin/user/{id}` body to the view. `UserSchema` requires `id`,
 * `email` and `username`; `user.id` (number) must also equal the requested ID,
 * as it is the sole identifier used by later PATCH and DELETE requests.
 * Returns `null` for any other shape.
 */
export function toAccountView(
	body: unknown,
	expectedId: number,
): AccountView | null {
	if (!isRecord(body) || !isRecord(body.user)) return null
	const { user } = body
	if (!isNumber(user.id) || user.id !== expectedId) return null
	if (!isString(user.username) || !isString(user.email)) return null
	const valid =
		optional(user.name, isString) &&
		optional(user.surname, isString) &&
		optional(user.createTimestamp, isNumber) &&
		optional(body.allowLogin, isBoolean) &&
		optional(body.permissions, isStringArray) &&
		optional(body.groups, isNumberArray)
	if (!valid) return null
	return {
		id: user.id,
		username: user.username,
		email: user.email,
		name: orUndefined(user.name as string | null),
		surname: orUndefined(user.surname as string | null),
		createTimestamp: orUndefined(user.createTimestamp as number | null),
		allowLogin: orUndefined(body.allowLogin as boolean | null),
		permissions: orUndefined(body.permissions as string[] | null),
		groups: orUndefined(body.groups as number[] | null),
	}
}

/** Validates `GET /admin/user/{id}/logins` (array; every item field optional). */
export function toLoginEntries(body: unknown): LoginEntryDto[] | null {
	if (!Array.isArray(body)) return null
	const entries: LoginEntryDto[] = []
	for (const item of body) {
		if (!isRecord(item)) return null
		const valid =
			optional(item.method, isString) &&
			optional(item.timestamp, isNumber) &&
			optional(item.success, isBoolean)
		if (!valid) return null
		entries.push({
			method: orUndefined(item.method as string | null),
			timestamp: orUndefined(item.timestamp as number | null),
			success: orUndefined(item.success as boolean | null),
		})
	}
	return entries
}

export type DetailsState =
	| { status: "loading" }
	| { status: "invalid_id" }
	/** 404 from `GET /admin/user/{id}`; no dependent request was sent. */
	| { status: "missing" }
	| { status: "error"; message: string }
	| {
			status: "ready"
			account: AccountView
			/** `null` when the login history request failed. */
			logins: LoginEntryDto[] | null
			loginsError?: string
	  }

const INVALID_DETAILS = "Serwer zwrócił niepełne lub nieprawidłowe dane konta."
const INVALID_LOGINS = "Serwer zwrócił nieprawidłowe dane historii logowań."

function messageOf(error: unknown, fallback: string): string {
	return isApiError(error) ? error.message : fallback
}

type DetailsClient = Pick<AccountsApiClient, "getUser" | "getLoginHistory">

/** Reads and validates the account; a 404 is reported as `missing`. */
async function readAccount(
	accounts: Pick<AccountsApiClient, "getUser">,
	userId: number,
	signal?: AbortSignal,
): Promise<
	| { ok: true; account: AccountView }
	| {
			ok: false
			state: { status: "missing" } | { status: "error"; message: string }
	  }
> {
	try {
		const body: unknown = await accounts.getUser(String(userId), signal)
		signal?.throwIfAborted()
		const account = toAccountView(body, userId)
		if (!account) {
			return { ok: false, state: { status: "error", message: INVALID_DETAILS } }
		}
		return { ok: true, account }
	} catch (error) {
		signal?.throwIfAborted()
		if (isApiError(error) && error.kind === "not_found") {
			return { ok: false, state: { status: "missing" } }
		}
		const message = messageOf(error, "Nie udało się pobrać danych konta.")
		return { ok: false, state: { status: "error", message } }
	}
}

/**
 * `UserEditPage.load(userId)` (slides 12 and 15): `GET /admin/user/{id}`
 * first; only when it returns account data is `GET /admin/user/{id}/logins`
 * sent. A failed history request keeps the account visible. Aborts propagate.
 */
export async function loadUserDetails(
	accounts: DetailsClient,
	userId: number,
	signal?: AbortSignal,
): Promise<DetailsState> {
	const read = await readAccount(accounts, userId, signal)
	if (!read.ok) return read.state
	const history = await readLoginHistory(accounts, read.account.id, signal)
	return { status: "ready", account: read.account, ...history }
}

/** Login history part of the `ready` state (a failure keeps its own error). */
export type LoginHistoryState = Pick<
	Extract<DetailsState, { status: "ready" }>,
	"logins" | "loginsError"
>

/** `GET /admin/user/{id}/logins`, validated. Aborts propagate. */
async function readLoginHistory(
	accounts: Pick<AccountsApiClient, "getLoginHistory">,
	userId: number,
	signal?: AbortSignal,
): Promise<LoginHistoryState> {
	try {
		const body: unknown = await accounts.getLoginHistory(String(userId), signal)
		signal?.throwIfAborted()
		const logins = toLoginEntries(body)
		return logins ? { logins } : { logins: null, loginsError: INVALID_LOGINS }
	} catch (error) {
		signal?.throwIfAborted()
		return {
			logins: null,
			loginsError: messageOf(error, "Nie udało się pobrać historii logowań."),
		}
	}
}

/**
 * Permission editor helpers. Values are kept exactly as received or typed:
 * the contract (`permissions: string[]`) allows any string, including commas,
 * newlines and surrounding whitespace, so nothing is split, trimmed or
 * normalised. Untouched entries are therefore sent back unchanged.
 */
export function addPermission(
	list: readonly string[],
	value: string,
): { ok: true; list: string[] } | { ok: false; error: string } {
	if (value.trim() === "") {
		return { ok: false, error: "Podaj nazwę uprawnienia." }
	}
	if (list.includes(value)) {
		return { ok: false, error: "To uprawnienie jest już na liście." }
	}
	return { ok: true, list: [...list, value] }
}

export function removePermission(
	list: readonly string[],
	index: number,
): string[] {
	return list.filter((_, i) => i !== index)
}

/**
 * `GET /admin/user/{id}` may omit `permissions`. An omitted list is unknown,
 * not empty: the PATCH replaces the whole array, so editing without the
 * current list as a baseline could drop permissions the account still has.
 */
export const PERMISSIONS_UNAVAILABLE =
	"Nie udało się odczytać bieżących uprawnień konta. Edycja uprawnień jest niedostępna, dopóki lista nie zostanie wczytana."

/** Whether the account's current permissions are known (an explicit array, possibly empty). */
export function permissionsKnown(
	account: AccountView,
): account is AccountView & { permissions: string[] } {
	return Array.isArray(account.permissions)
}

/**
 * Whether the refetched permissions confirm the requested array. The refetch
 * must return an explicit array (an omitted field confirms nothing, not even
 * a request for `[]`). The contract sets no uniqueness constraint, so entries
 * are compared as a multiset: order may differ, but every value must appear
 * exactly as many times as requested (removing one of two identical entries
 * is not confirmed while both are still returned).
 */
export function samePermissions(
	requested: readonly string[],
	refetched: readonly string[] | undefined,
): boolean {
	if (!Array.isArray(refetched) || refetched.length !== requested.length) {
		return false
	}
	const counts = new Map<string, number>()
	for (const p of requested) counts.set(p, (counts.get(p) ?? 0) + 1)
	for (const p of refetched) {
		const left = counts.get(p)
		if (!left) return false
		counts.set(p, left - 1)
	}
	return true
}

export type PendingAction =
	| { kind: "lock" }
	| { kind: "unlock" }
	| { kind: "permissions"; permissions: string[] }
	| { kind: "deactivate" }

export type ActionOutcome =
	/**
	 * The backend confirmed the change (refetch or DELETE response). After an
	 * unlock, `history` is the login history re-read as part of
	 * `UserEditPage.load(userId)` (slides 12 and 15).
	 */
	| {
			status: "confirmed"
			message: string
			account?: AccountView
			history?: LoginHistoryState
	  }
	/**
	 * Not applied or not confirmed. `account` is the freshly read state when
	 * available; otherwise the displayed data was not changed by the action.
	 */
	| { status: "rejected"; message: string; account?: AccountView }
	/** The write may have been applied but the refetch failed: reload the page. */
	| { status: "stale"; message: string }
	/** The PATCH or the refetch returned 404 ("User doesn't exist"). */
	| { status: "missing"; message: string }

const TEXTS = {
	lock: {
		done: "Logowanie zablokowane.",
		failed: "Nie udało się zablokować konta.",
	},
	unlock: {
		done: "Konto odblokowane.",
		failed: "Nie udało się odblokować konta.",
	},
	permissions: {
		done: "Uprawnienia zapisane.",
		failed: "Nie udało się zapisać uprawnień.",
	},
	deactivate: {
		done: "Konto zostało dezaktywowane.",
		failed: "Nie udało się dezaktywować konta.",
	},
} as const

export function describeAction(action: PendingAction): {
	title: string
	body: string
	confirm: string
} {
	switch (action.kind) {
		case "lock":
			return {
				title: "Zablokować logowanie?",
				body: "Użytkownik nie będzie mógł się zalogować do czasu odblokowania.",
				confirm: "Zablokuj logowanie",
			}
		case "unlock":
			return {
				title: "Odblokować logowanie?",
				body: "Użytkownik odzyska możliwość logowania.",
				confirm: "Odblokuj logowanie",
			}
		case "permissions":
			return {
				title: "Zapisać uprawnienia?",
				// The values are listed separately by the view: joining them would
				// be ambiguous for values containing separators.
				body: action.permissions.length
					? `Konto będzie miało następujące uprawnienia (${action.permissions.length}):`
					: "Konto nie będzie miało żadnych uprawnień.",
				confirm: "Zapisz uprawnienia",
			}
		case "deactivate":
			return {
				title: "Dezaktywować konto?",
				body: "Konto zostanie dezaktywowane w module kont.",
				confirm: "Dezaktywuj konto",
			}
	}
}

type ActionsClient = Pick<
	AccountsApiClient,
	"getUser" | "getLoginHistory" | "updateUser" | "deactivateUsers"
>

const MISSING_ACCOUNT = "Konto nie istnieje."

/**
 * PATCH, then re-read the account. Success is reported only when the
 * refetched state shows the requested value. A PATCH 404 means M3 reports the
 * account as missing; other PATCH failures leave its existence unresolved and
 * keep the current view. A confirmed unlock also re-reads the login history.
 */
async function patchAndVerify(
	accounts: ActionsClient,
	account: AccountView,
	action: Exclude<PendingAction, { kind: "deactivate" }>,
): Promise<ActionOutcome> {
	const texts = TEXTS[action.kind]
	if (action.kind === "permissions" && !permissionsKnown(account)) {
		return { status: "rejected", message: PERMISSIONS_UNAVAILABLE }
	}
	const allowLogin = action.kind === "unlock"
	const changes =
		action.kind === "permissions"
			? { permissions: action.permissions }
			: { allowLogin }
	try {
		await accounts.updateUser(String(account.id), changes)
	} catch (error) {
		if (isApiError(error) && error.kind === "not_found") {
			return { status: "missing", message: MISSING_ACCOUNT }
		}
		return {
			status: "rejected",
			message: `${texts.failed} ${messageOf(error, "")}`.trim(),
		}
	}

	const read = await readAccount(accounts, account.id)
	if (!read.ok) {
		if (read.state.status === "missing") {
			return { status: "missing", message: MISSING_ACCOUNT }
		}
		return {
			status: "stale",
			message: `Nie udało się potwierdzić zmiany: ponowny odczyt konta nie powiódł się. ${read.state.message}`,
		}
	}

	const applied =
		action.kind === "permissions"
			? samePermissions(action.permissions, read.account.permissions)
			: read.account.allowLogin === allowLogin
	if (!applied) {
		return {
			status: "rejected",
			message: `${texts.failed} Serwer nie potwierdził zmiany.`,
			account: read.account,
		}
	}
	// Unlock completes with `UserEditPage.load(userId)`: account, then history.
	const history =
		action.kind === "unlock"
			? await readLoginHistory(accounts, read.account.id)
			: undefined
	return {
		status: "confirmed",
		message: texts.done,
		account: read.account,
		...(history && { history }),
	}
}

/**
 * Single-account deactivation: the numeric `user.id` is sent as a one-element
 * `DELETE /admin/user` array and success requires it in the numeric response.
 */
async function deactivateAndVerify(
	accounts: ActionsClient,
	account: AccountView,
): Promise<ActionOutcome> {
	try {
		const done = await accounts.deactivateUsers([account.id])
		return done.includes(account.id)
			? { status: "confirmed", message: TEXTS.deactivate.done }
			: {
					status: "rejected",
					message: `${TEXTS.deactivate.failed} Serwer nie potwierdził dezaktywacji.`,
				}
	} catch (error) {
		return {
			status: "rejected",
			message: `${TEXTS.deactivate.failed} ${messageOf(error, "")}`.trim(),
		}
	}
}

export interface UserEditActions {
	readonly pending: PendingAction | null
	readonly busy: boolean
	/** Opens the confirmation step. Ignored (false) while a request runs. */
	request(action: PendingAction): boolean
	/** Closes the confirmation without any request. Ignored while busy. */
	cancel(): boolean
	/**
	 * Sends the pending action once. Returns `null` when nothing is pending or
	 * a request is already in flight (repeated submit).
	 */
	confirm(account: AccountView): Promise<ActionOutcome | null>
}

export function createUserEditActions(
	accounts: ActionsClient,
): UserEditActions {
	let pending: PendingAction | null = null
	let busy = false
	return {
		get pending() {
			return pending
		},
		get busy() {
			return busy
		},
		request(action) {
			if (busy) return false
			pending = action
			return true
		},
		cancel() {
			if (busy) return false
			pending = null
			return true
		},
		async confirm(account) {
			if (busy || !pending) return null
			const action = pending
			busy = true
			try {
				return action.kind === "deactivate"
					? await deactivateAndVerify(accounts, account)
					: await patchAndVerify(accounts, account, action)
			} finally {
				busy = false
				pending = null
			}
		},
	}
}

/**
 * Confirmation submit handler used by the view. A submit while a request is
 * in flight (or with nothing pending) is rejected before any UI change and
 * returns `null`; otherwise `onStart` runs once, synchronously, and
 * `onSettled` runs once with the outcome of the original operation, so the
 * dialog and controls stay busy until that operation has finished.
 */
export function submitConfirmation(
	actions: UserEditActions,
	account: AccountView,
	ui: { onStart(): void; onSettled(outcome: ActionOutcome): void },
): Promise<void> | null {
	if (actions.busy || !actions.pending) return null
	const run = actions.confirm(account)
	ui.onStart()
	return run.then(
		(outcome) => {
			if (outcome) ui.onSettled(outcome)
		},
		() => {
			// Not expected (failures are mapped to outcomes); the result is
			// unknown, so the view reloads instead of staying busy.
			ui.onSettled({
				status: "stale",
				message: "Nie udało się ustalić wyniku operacji.",
			})
		},
	)
}
