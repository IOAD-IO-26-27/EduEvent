"use client"

import Link from "next/link"
import { useRouter } from "next/navigation"
import { useEffect, useRef, useState, type ReactNode } from "react"
import styles from "../admin.module.css"
import { onSessionExpired, onSharedSessionChanged } from "../_lib/api/session"
import { checkAdminAccess, type AccessResult } from "../_lib/checkAdminAccess"
import { M2_ROUTES } from "../_lib/routes"

type GuardState = AccessResult | "checking" | "expired"

export default function AdminGuard({ children }: { children: ReactNode }) {
	const router = useRouter()
	const [state, setState] = useState<GuardState>("checking")
	const retry = useRef<() => void>(null)

	useEffect(() => {
		let current: AbortController | undefined

		function verify() {
			current?.abort()
			const attempt = new AbortController()
			current = attempt
			void checkAdminAccess(attempt.signal).then(
				(result) => {
					if (!attempt.signal.aborted) setState(result)
				},
				() => {
					if (!attempt.signal.aborted) setState("error")
				},
			)
		}

		function reverify() {
			setState("checking")
			verify()
		}

		const offChange = onSharedSessionChanged(reverify)
		const offExpiry = onSessionExpired(() => {
			current?.abort()
			setState("expired")
		})
		retry.current = reverify
		verify()

		return () => {
			current?.abort()
			offChange()
			offExpiry()
			retry.current = null
		}
	}, [])

	useEffect(() => {
		if (state === "no_session" || state === "expired") {
			router.replace(M2_ROUTES.login)
		}
	}, [router, state])

	if (state === "granted") return children

	const redirecting = state === "no_session" || state === "expired"
	const message = {
		checking: "Sprawdzanie dostępu…",
		no_session: "Zaloguj się, aby przejść do panelu.",
		expired: "Sesja wygasła. Zaloguj się ponownie.",
		denied: "Brak uprawnień do panelu administratora.",
		error: "Nie udało się zweryfikować dostępu.",
	}[state]

	return (
		<main className={styles.guard} lang="pl">
			<div className={styles.panel}>
				<h1 className={styles.pageTitle} role="status">
					{message}
				</h1>
				{state === "error" && (
					<button
						type="button"
						className={styles.guardAction}
						onClick={() => retry.current?.()}
					>
						Spróbuj ponownie
					</button>
				)}
				{redirecting && (
					<Link href={M2_ROUTES.login} className={styles.guardAction}>
						Przejdź do logowania
					</Link>
				)}
			</div>
		</main>
	)
}
