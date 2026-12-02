import type { ApiTransport } from "./http"
import type {
	ReportExportFormat,
	ReportFile,
	SystemReportDto,
	SystemReportQuery,
} from "./types"

const EXPORT_MIME: Record<ReportExportFormat, string> = {
	csv: "text/csv",
	pdf: "application/pdf",
}

/** Extracts a filename from Content-Disposition, falling back to a local default. */
export function filenameFromDisposition(
	disposition: string | null,
	fallback: string,
): string {
	if (!disposition) return fallback
	const ext = /filename\*\s*=\s*(?:UTF-8|utf-8)''([^;]+)/.exec(disposition)
	if (ext) {
		try {
			return decodeURIComponent(ext[1].trim().replace(/^"|"$/g, ""))
		} catch {
			// fall through to the plain parameter
		}
	}
	const plain = /filename\s*=\s*("([^"]*)"|[^;]+)/.exec(disposition)
	const value = plain ? (plain[2] ?? plain[1]).trim() : ""
	return value !== "" ? value : fallback
}

/** Client of ISearchReportsAPI (Module 6) — deck slide 10 `SearchAndReportsApiClient`. */
export interface SearchAndReportsApiClient {
	/** Resolves to `null` when the successful response carries no body. */
	getSystemReport(
		query?: SystemReportQuery,
		signal?: AbortSignal,
	): Promise<SystemReportDto | null>
	exportSystemReport(
		format: ReportExportFormat,
		signal?: AbortSignal,
	): Promise<ReportFile>
}

export function createSearchAndReportsApiClient(
	transport: ApiTransport,
): SearchAndReportsApiClient {
	return {
		getSystemReport(query = {}, signal) {
			return transport.optionalJson<SystemReportDto>({
				method: "GET",
				path: "/admin/reports",
				query: { startDate: query.startDate, endDate: query.endDate },
				signal,
			})
		},
		async exportSystemReport(format, signal) {
			const result = await transport.binary({
				method: "GET",
				path: "/admin/reports/export",
				query: { format },
				accept: EXPORT_MIME[format],
				signal,
			})
			return {
				blob: result.blob,
				contentType: result.contentType || EXPORT_MIME[format],
				filename: filenameFromDisposition(
					result.contentDisposition,
					`eduevent-raport.${format}`,
				),
			}
		},
	}
}
