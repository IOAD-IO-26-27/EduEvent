"use client"

import { useCallback, useEffect, useRef, useState } from "react"
import styles from "../admin.module.css"
import { adminApi } from "../_lib/api"
import { loadDashboard, type DashboardState } from "../_lib/dashboard"
import ReportCounters, {
	useLiveRegionArmed,
	type ReportCountersCopy,
} from "./ReportCounters"

const DASHBOARD_COPY: ReportCountersCopy = {
	empty: "Brak danych raportu do wyświetlenia.",
	errorPrefix: "Nie udało się pobrać metryk.",
	allZero: "System nie zawiera jeszcze żadnych danych.",
}

/** Counters of `DashboardPage` fetched from `GET /admin/reports` (Module 6). */
export default function DashboardMetrics() {
	const [state, setState] = useState<DashboardState>({ status: "loading" })
	const current = useRef<AbortController | null>(null)

	const fetchReport = useCallback(() => {
		current.current?.abort()
		const attempt = new AbortController()
		current.current = attempt
		void loadDashboard(adminApi.reports, attempt.signal).then(
			(next) => {
				if (!attempt.signal.aborted) setState(next)
			},
			() => {
				// Aborted: a newer request or unmount owns the state.
			},
		)
	}, [])

	const retry = useCallback(() => {
		setState({ status: "loading" })
		fetchReport()
	}, [fetchReport])

	useEffect(() => {
		fetchReport()
		return () => current.current?.abort()
	}, [fetchReport])

	// The live region must already be in the DOM (empty) before its text is
	// set, otherwise the initial loading message may not be announced.
	const liveRegionArmed = useLiveRegionArmed()

	const loading = state.status === "loading"
	return (
		<>
			{/* Persistent, outside the aria-busy subtree; its text changes from
			    empty to the message each time a load (or retry) starts. */}
			<p className={styles.srOnly} role="status" aria-live="polite">
				{liveRegionArmed && loading ? "Ładowanie metryk…" : ""}
			</p>
			<section aria-labelledby="dashboard-metrics-title" aria-busy={loading}>
				<h2 id="dashboard-metrics-title" className={styles.sectionTitle}>
					Metryki systemu
				</h2>
				<ReportCounters state={state} onRetry={retry} copy={DASHBOARD_COPY} />
			</section>
		</>
	)
}
