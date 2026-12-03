"use client"

import { useCallback, useEffect, useRef, useState, type FormEvent } from "react"
import styles from "../admin.module.css"
import ReportCounters, {
	useLiveRegionArmed,
	type ReportCountersCopy,
} from "../_components/ReportCounters"
import {
	adminApi,
	type ReportExportFormat,
	type SystemReportQuery,
} from "../_lib/api"
import {
	EXPORT_LABELS,
	exportReport,
	loadReport,
	readReportRange,
	saveWithBrowser,
	type ReportState,
} from "../_lib/reports"
import reports from "./reports.module.css"

type Feedback = { message: string; error: boolean }

const FORMATS: readonly ReportExportFormat[] = ["csv", "pdf"]

const REPORT_COPY: ReportCountersCopy = {
	empty: "Brak danych raportu dla wybranego zakresu.",
	errorPrefix: "Nie udało się pobrać zestawienia.",
	allZero: "Brak aktywności w wybranym okresie.",
}

/** `ReportsPage` body: system report with a date range and CSV/PDF export. */
export default function ReportsView() {
	const [state, setState] = useState<ReportState>({ status: "loading" })
	const [query, setQuery] = useState<SystemReportQuery>({})
	const [attempt, setAttempt] = useState(0)
	const [rangeError, setRangeError] = useState<string | null>(null)
	const [exporting, setExporting] = useState<ReportExportFormat | null>(null)
	const [feedback, setFeedback] = useState<Feedback | null>(null)
	const exportPending = useRef(false)
	const lifetime = useRef<AbortController | null>(null)
	const startInput = useRef<HTMLInputElement>(null)

	useEffect(() => {
		const controller = new AbortController()
		void loadReport(adminApi.reports, query, controller.signal).then(
			(next) => {
				if (!controller.signal.aborted) setState(next)
			},
			() => {
				// Aborted: a newer range or unmount owns the state.
			},
		)
		return () => controller.abort()
	}, [query, attempt])

	useEffect(() => {
		const controller = new AbortController()
		lifetime.current = controller
		return () => controller.abort()
	}, [])

	function applyRange(event: FormEvent<HTMLFormElement>) {
		event.preventDefault()
		const fields = new FormData(event.currentTarget)
		try {
			const next = readReportRange(
				String(fields.get("startDate") ?? ""),
				String(fields.get("endDate") ?? ""),
			)
			setRangeError(null)
			setState({ status: "loading" })
			setQuery(next)
		} catch (error) {
			setRangeError(
				error instanceof RangeError ? error.message : "Niepoprawny zakres.",
			)
			startInput.current?.focus()
		}
	}

	/** The browser clears the inputs (default reset action); reload unfiltered. */
	function clearRange() {
		setRangeError(null)
		setState({ status: "loading" })
		setQuery({})
	}

	const retry = useCallback(() => {
		setState({ status: "loading" })
		setAttempt((current) => current + 1)
	}, [])

	async function download(format: ReportExportFormat) {
		const signal = lifetime.current?.signal
		if (!signal || signal.aborted || exportPending.current) return
		exportPending.current = true
		setExporting(format)
		setFeedback(null)
		try {
			const result = await exportReport(
				adminApi.reports,
				format,
				saveWithBrowser,
				signal,
			)
			if (signal.aborted) return
			if (result.status === "success") {
				setFeedback({
					message: `Plik ${result.filename} przekazano do zapisu.`,
					error: false,
				})
			} else {
				const label = EXPORT_LABELS[format]
				setFeedback({
					message: `Eksport ${label} nie powiódł się. ${result.message}`,
					error: true,
				})
			}
		} catch {
			// Aborted on unmount.
		} finally {
			exportPending.current = false
			if (!signal.aborted) setExporting(null)
		}
	}

	// Arm the live region one tick after mount so the initial load is announced.
	const liveRegionArmed = useLiveRegionArmed()
	const loading = state.status === "loading"
	const filtered = query.startDate !== undefined || query.endDate !== undefined

	return (
		<>
			<p className={styles.srOnly} role="status" aria-live="polite">
				{liveRegionArmed && loading ? "Ładowanie zestawienia…" : ""}
				{exporting ? `Generowanie pliku ${EXPORT_LABELS[exporting]}…` : ""}
			</p>

			<section className={styles.panel} aria-labelledby="report-range-title">
				<h2 id="report-range-title" className={reports.heading}>
					Zakres dat
				</h2>
				<form
					className={reports.form}
					onSubmit={applyRange}
					onReset={clearRange}
					noValidate
				>
					<label>
						Od
						<input
							ref={startInput}
							type="datetime-local"
							name="startDate"
							aria-invalid={rangeError !== null}
							aria-describedby={rangeError ? "report-range-error" : undefined}
						/>
					</label>
					<label>
						Do
						<input
							type="datetime-local"
							name="endDate"
							aria-invalid={rangeError !== null}
							aria-describedby={rangeError ? "report-range-error" : undefined}
						/>
					</label>
					<div className={reports.actions}>
						<button type="submit" className={reports.primary}>
							Pokaż zestawienie
						</button>
						<button type="reset">Wyczyść</button>
					</div>
				</form>
				{rangeError && (
					<p id="report-range-error" role="alert" className={reports.error}>
						{rangeError}
					</p>
				)}
			</section>

			<section aria-labelledby="report-summary-title" aria-busy={loading}>
				<h2 id="report-summary-title" className={styles.sectionTitle}>
					Zestawienie systemowe
					<span className={reports.scope}>
						{filtered ? " · wybrany zakres dat" : " · cały okres"}
					</span>
				</h2>
				<ReportCounters state={state} onRetry={retry} copy={REPORT_COPY} />
			</section>

			<section
				className={`${styles.panel} ${reports.panelGap}`}
				aria-labelledby="report-export-title"
			>
				<h2 id="report-export-title" className={reports.heading}>
					Eksport raportu
				</h2>
				<p className={`${reports.note} ${styles.panelMuted}`}>
					Plik generuje moduł raportów (M6). Eksport obejmuje pełny raport
					systemowy — interfejs eksportu nie przyjmuje zakresu dat.
				</p>
				<div className={reports.actions}>
					{FORMATS.map((format) => (
						<button
							key={format}
							type="button"
							className={reports.primary}
							disabled={exporting !== null}
							aria-busy={exporting === format}
							onClick={() => void download(format)}
						>
							{exporting === format
								? `Generowanie ${EXPORT_LABELS[format]}…`
								: `Pobierz ${EXPORT_LABELS[format]}`}
						</button>
					))}
				</div>
				{feedback && (
					<p
						role={feedback.error ? "alert" : "status"}
						className={feedback.error ? reports.error : reports.success}
					>
						{feedback.message}
					</p>
				)}
			</section>
		</>
	)
}
