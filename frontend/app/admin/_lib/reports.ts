import { isApiError, type ApiErrorKind } from "./api/http"
import {
	EXPORT_MEDIA_TYPES,
	type SearchAndReportsApiClient,
} from "./api/reports"
import type {
	ReportExportFormat,
	ReportFile,
	SystemReportQuery,
} from "./api/types"
import { toDashboardState, type DashboardState } from "./dashboard"

/**
 * Parses a `datetime-local` value (the user's local wall-clock time) to
 * whole Unix epoch seconds. Empty input yields `undefined`, invalid `NaN`.
 */
function toEpochSeconds(value: string): number | undefined {
	const trimmed = value.trim()
	if (trimmed === "") return undefined
	const millis = Date.parse(trimmed)
	return Number.isNaN(millis) ? Number.NaN : Math.floor(millis / 1000)
}

/**
 * Converts the `datetime-local` values of the report range form to the
 * `startDate` / `endDate` query numbers of `GET /admin/reports`.
 *
 * The contract types both as plain `number`; the confirmed encoding agreed
 * with M6 is Unix epoch seconds (integer, UTC). Empty fields are omitted so
 * the server applies its default range.
 */
export function readReportRange(
	start: string,
	end: string,
): SystemReportQuery {
	const from = toEpochSeconds(start)
	const to = toEpochSeconds(end)
	if (Number.isNaN(from) || Number.isNaN(to)) {
		throw new RangeError("Podaj poprawne daty zakresu raportu.")
	}
	if (from !== undefined && to !== undefined && from >= to) {
		throw new RangeError("Data początkowa musi być wcześniejsza niż końcowa.")
	}
	return { startDate: from, endDate: to }
}

export type ReportState = DashboardState

function reportErrorState(error: unknown): ReportState {
	if (isApiError(error)) {
		return { status: "error", kind: error.kind, message: error.message }
	}
	return {
		status: "error",
		kind: "unknown",
		message: "Nie udało się pobrać zestawienia systemowego.",
	}
}

/**
 * `ReportsPage.load(startDate?, endDate?)` (deck slide 9): fetches the full
 * system report from M6 with the optional date range. Counter validation is
 * shared with the dashboard. Aborts propagate so a superseded range never
 * overwrites a newer one.
 */
export async function loadReport(
	reports: Pick<SearchAndReportsApiClient, "getSystemReport">,
	query: SystemReportQuery,
	signal?: AbortSignal,
): Promise<ReportState> {
	try {
		const body: unknown = await reports.getSystemReport(query, signal)
		signal?.throwIfAborted()
		return toDashboardState(body)
	} catch (error) {
		signal?.throwIfAborted()
		return reportErrorState(error)
	}
}

export const EXPORT_LABELS: Record<ReportExportFormat, string> = {
	csv: "CSV",
	pdf: "PDF",
}

/** Media type without parameters, lower-cased (`Text/CSV; charset=x` → `text/csv`). */
export function essenceOf(contentType: string): string {
	return contentType.split(";")[0].trim().toLowerCase()
}

/** Removes path separators and control characters from a server filename. */
export function safeFilename(name: string, format: ReportExportFormat): string {
	const cleaned = Array.from(name)
		.filter((char) => {
			const code = char.charCodeAt(0)
			return code > 0x1f && code !== 0x7f
		})
		.join("")
		.replace(/[\\/]/g, "_")
		.replace(/^\.+/, "")
		.trim()
	return cleaned !== "" ? cleaned : `eduevent-raport.${format}`
}

/** Saves a downloaded blob to disk; injectable so tests need no DOM. */
export type FileSaver = (file: ReportFile) => void

/** Browser saver: temporary object URL and an `<a download>` click. */
export const saveWithBrowser: FileSaver = (file) => {
	const url = URL.createObjectURL(file.blob)
	try {
		const link = document.createElement("a")
		link.href = url
		link.download = file.filename
		link.rel = "noopener"
		link.style.display = "none"
		document.body.appendChild(link)
		link.click()
		link.remove()
	} finally {
		// Revoke after the click has been dispatched to the download manager.
		setTimeout(() => URL.revokeObjectURL(url), 0)
	}
}

export type ExportResult =
	| { status: "success"; filename: string }
	| {
			status: "error"
			kind: ApiErrorKind | "invalid" | "unknown"
			message: string
	  }

/**
 * `ReportsPage.exportReport(format)` (deck slide 9): downloads the
 * M6-generated binary from `GET /admin/reports/export?format=…` with Bearer
 * authorization and saves it. The contract defines only `format` for export,
 * so the on-screen date range is not sent.
 */
export async function exportReport(
	reports: Pick<SearchAndReportsApiClient, "exportSystemReport">,
	format: ReportExportFormat,
	save: FileSaver,
	signal?: AbortSignal,
): Promise<ExportResult> {
	let file: ReportFile
	try {
		file = await reports.exportSystemReport(format, signal)
		signal?.throwIfAborted()
	} catch (error) {
		signal?.throwIfAborted()
		if (isApiError(error)) {
			return { status: "error", kind: error.kind, message: error.message }
		}
		return {
			status: "error",
			kind: "unknown",
			message: "Nie udało się wygenerować pliku raportu.",
		}
	}

	// Only the contract media type of the requested format is saved; a
	// missing, error-page or other-format response is never reported as
	// a successful export.
	if (
		essenceOf(file.contentType) !== EXPORT_MEDIA_TYPES[format] ||
		file.blob.size === 0
	) {
		return {
			status: "error",
			kind: "invalid",
			message: `Serwer nie zwrócił pliku ${EXPORT_LABELS[format]}.`,
		}
	}

	const filename = safeFilename(file.filename, format)
	try {
		save({ ...file, filename })
	} catch {
		return {
			status: "error",
			kind: "unknown",
			message: "Nie udało się zapisać pliku na dysku.",
		}
	}
	return { status: "success", filename }
}
