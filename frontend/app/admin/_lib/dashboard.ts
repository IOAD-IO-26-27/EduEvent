import { isApiError, type ApiErrorKind } from "./api/http"
import type { SearchAndReportsApiClient } from "./api/reports"
import type { SystemReportDto } from "./api/types"

/** Counter key of `SystemReportDto` (GET /admin/reports). */
export type DashboardCounterKey = keyof SystemReportDto

export interface DashboardCounter {
	key: DashboardCounterKey
	label: string
	value: number
}

const REQUIRED_COUNTERS: readonly [DashboardCounterKey, string][] = [
	["totalUsers", "Użytkownicy"],
	["totalEvents", "Wydarzenia"],
	["totalRegistrations", "Zapisy"],
	["totalAttendances", "Obecności"],
]

const OPTIONAL_COUNTERS: readonly [DashboardCounterKey, string][] = [
	["activeUsers", "Aktywni użytkownicy"],
	["publishedEvents", "Opublikowane wydarzenia"],
]

function isCount(value: unknown): value is number {
	return typeof value === "number" && Number.isFinite(value)
}

export interface DashboardError {
	status: "error"
	kind: ApiErrorKind | "invalid" | "unknown"
	message: string
}

export type DashboardState =
	| { status: "loading" }
	/** The response carried no counters at all (e.g. `null` or `{}`). */
	| { status: "empty" }
	| { status: "ready"; counters: DashboardCounter[]; allZero: boolean }
	| DashboardError

/**
 * Maps a `GET /admin/reports` body to displayed counters. The four counters
 * the contract marks as required must be finite numbers; the optional
 * `activeUsers` and `publishedEvents` are shown only when present.
 */
export function toDashboardState(body: unknown): DashboardState {
	if (body === null || body === undefined) return { status: "empty" }
	if (typeof body !== "object" || Array.isArray(body)) return invalidResponse()

	const report = body as Record<string, unknown>
	const known = [...REQUIRED_COUNTERS, ...OPTIONAL_COUNTERS]
	const present = (key: string) =>
		report[key] !== undefined && report[key] !== null
	if (!known.some(([key]) => present(key))) return { status: "empty" }
	if (!REQUIRED_COUNTERS.every(([key]) => isCount(report[key]))) {
		return invalidResponse()
	}

	const counters: DashboardCounter[] = []
	for (const [key, label] of REQUIRED_COUNTERS) {
		counters.push({ key, label, value: report[key] as number })
	}
	for (const [key, label] of OPTIONAL_COUNTERS) {
		const value = report[key]
		if (isCount(value)) counters.push({ key, label, value })
	}
	return {
		status: "ready",
		counters,
		allZero: counters.every((counter) => counter.value === 0),
	}
}

function invalidResponse(): DashboardError {
	return {
		status: "error",
		kind: "invalid",
		message: "Serwer zwrócił niepełne lub nieprawidłowe dane raportu.",
	}
}

export function dashboardErrorState(error: unknown): DashboardError {
	if (isApiError(error)) {
		return { status: "error", kind: error.kind, message: error.message }
	}
	return {
		status: "error",
		kind: "unknown",
		message: "Nie udało się pobrać metryk systemu.",
	}
}

/**
 * `DashboardPage.load()` (deck slide 9): fetches the system report from M6
 * without date filters. Aborts propagate so a stale response is never shown.
 */
export async function loadDashboard(
	reports: Pick<SearchAndReportsApiClient, "getSystemReport">,
	signal?: AbortSignal,
): Promise<DashboardState> {
	try {
		const body: unknown = await reports.getSystemReport({}, signal)
		signal?.throwIfAborted()
		return toDashboardState(body)
	} catch (error) {
		signal?.throwIfAborted()
		return dashboardErrorState(error)
	}
}

/**
 * The contract types counters as plain `number` without an integer or
 * precision constraint, so the display must not round them. Integer digits
 * use Polish grouping; the fraction is the exact digit sequence of the
 * parsed value.
 */
const INTEGER_FORMAT = new Intl.NumberFormat("pl-PL", {
	maximumFractionDigits: 0,
	useGrouping: true,
})

const SYMBOL_PARTS = new Intl.NumberFormat("pl-PL").formatToParts(-1.5)
const DECIMAL_SEPARATOR =
	SYMBOL_PARTS.find((part) => part.type === "decimal")?.value ?? ","
const MINUS_SIGN =
	SYMBOL_PARTS.find((part) => part.type === "minusSign")?.value ?? "-"

/**
 * Expands the shortest round-trip representation of a finite, non-negative
 * number (`String(value)`, which may use exponent notation) into plain
 * integer and fraction digit strings without changing its value.
 */
function plainDigits(value: number): [string, string] {
	const [mantissa, exponent = "0"] = String(value).toLowerCase().split("e")
	const [whole, fraction = ""] = mantissa.split(".")
	const digits = whole + fraction
	const point = whole.length + Number(exponent)

	let integer: string
	let decimals: string
	if (point <= 0) {
		integer = "0"
		decimals = "0".repeat(-point) + digits
	} else if (point >= digits.length) {
		integer = digits + "0".repeat(point - digits.length)
		decimals = ""
	} else {
		integer = digits.slice(0, point)
		decimals = digits.slice(point)
	}
	return [integer.replace(/^0+(?=\d)/, ""), decimals.replace(/0+$/, "")]
}

export function formatCount(value: number): string {
	if (!Number.isFinite(value)) return String(value)
	const [integer, decimals] = plainDigits(Math.abs(value))
	const grouped = INTEGER_FORMAT.format(BigInt(integer))
	const sign = value < 0 ? MINUS_SIGN : ""
	return decimals
		? `${sign}${grouped}${DECIMAL_SEPARATOR}${decimals}`
		: `${sign}${grouped}`
}
