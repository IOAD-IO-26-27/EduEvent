"use client"

import { useEffect, useState } from "react"
import styles from "../admin.module.css"
import { formatCount, type DashboardState } from "../_lib/dashboard"

/** Page-specific copy of the shared M6 counter renderer. */
export interface ReportCountersCopy {
	/** Shown when the successful response carries no report. */
	empty: string
	/** Prefix of the error message; the API error message follows it. */
	errorPrefix: string
	/** Shown below the grid when every counter is zero. */
	allZero: string
}

/**
 * A polite live region must already be in the DOM (empty) before its text is
 * set, otherwise the initial loading message may not be announced. Returns
 * `true` one tick after mount.
 */
export function useLiveRegionArmed(): boolean {
	const [armed, setArmed] = useState(false)
	useEffect(() => {
		const timer = setTimeout(() => setArmed(true), 0)
		return () => clearTimeout(timer)
	}, [])
	return armed
}

/**
 * Loading skeleton, empty / error states with retry, and the counter grid of
 * a `GET /admin/reports` result. Shared by `DashboardPage` and `ReportsPage`.
 */
export default function ReportCounters({
	state,
	onRetry,
	copy,
}: {
	state: DashboardState
	onRetry: () => void
	copy: ReportCountersCopy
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
					<p>{copy.empty}</p>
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
					<p>
						{copy.errorPrefix} {state.message}
					</p>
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
							{copy.allZero}
						</p>
					) : null}
				</>
			)
	}
}
