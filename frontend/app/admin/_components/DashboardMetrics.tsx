"use client"

import { useCallback, useEffect, useRef, useState } from "react"
import styles from "../admin.module.css"
import { adminApi } from "../_lib/api"
import {
	formatCount,
	loadDashboard,
	type DashboardState,
} from "../_lib/dashboard"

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
	const [liveRegionArmed, setLiveRegionArmed] = useState(false)
	useEffect(() => {
		const timer = setTimeout(() => setLiveRegionArmed(true), 0)
		return () => clearTimeout(timer)
	}, [])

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
				<MetricsBody state={state} onRetry={retry} />
			</section>
		</>
	)
}

function MetricsBody({
	state,
	onRetry,
}: {
	state: DashboardState
	onRetry: () => void
}) {
	switch (state.status) {
		case "loading":
			return (
				<ul className={styles.metrics} aria-hidden="true">
					{[0, 1, 2, 3].map((i) => (
						<li
							key={i}
							className={`${styles.metric} ${styles.metricSkeleton}`}
						/>
					))}
				</ul>
			)
		case "empty":
			return (
				<div className={`${styles.panel} ${styles.panelMuted}`} role="status">
					<p>Brak danych raportu do wyświetlenia.</p>
					<button
						type="button"
						className={styles.guardAction}
						onClick={onRetry}
					>
						Odśwież
					</button>
				</div>
			)
		case "error":
			return (
				<div className={`${styles.panel} ${styles.alert}`} role="alert">
					<p>Nie udało się pobrać metryk. {state.message}</p>
					<button
						type="button"
						className={styles.guardAction}
						onClick={onRetry}
					>
						Spróbuj ponownie
					</button>
				</div>
			)
		case "ready":
			return (
				<>
					<dl className={styles.metrics}>
						{state.counters.map((counter) => (
							<div key={counter.key} className={styles.metric}>
								<dt className={styles.metricLabel}>{counter.label}</dt>
								<dd className={styles.metricValue}>
									{formatCount(counter.value)}
								</dd>
							</div>
						))}
					</dl>
					{state.allZero ? (
						<p className={`${styles.metricsNote} ${styles.panelMuted}`}>
							System nie zawiera jeszcze żadnych danych.
						</p>
					) : null}
				</>
			)
	}
}
