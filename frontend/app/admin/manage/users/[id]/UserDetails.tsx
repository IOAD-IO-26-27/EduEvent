"use client"

import Link from "next/link"
import { useCallback, useEffect, useRef, useState, type FormEvent } from "react"
import { adminApi } from "../../../_lib/api"
import type { LoginEntryDto } from "../../../_lib/api/types"
import { ADMIN_ROUTES } from "../../../_lib/routes"
import {
	addPermission,
	createUserEditActions,
	describeAction,
	loadUserDetails,
	parseUserId,
	PERMISSIONS_UNAVAILABLE,
	permissionsKnown,
	removePermission,
	submitConfirmation,
	type AccountView,
	type ActionOutcome,
	type DetailsState,
	type PendingAction,
} from "../../../_lib/userDetails"
import admin from "../../../admin.module.css"
import users from "../users.module.css"
import styles from "./details.module.css"

type Notice = { tone: "success" | "error"; text: string }

function formatTimestamp(value?: number): string {
	return value == null ? "—" : new Date(value).toLocaleString("pl-PL")
}

function loginLabel(allowLogin?: boolean): string {
	if (allowLogin === undefined) return "Brak danych"
	return allowLogin ? "Dozwolone" : "Zablokowane"
}

/** `UserEditPage` body: details, login history and account actions (M3). */
export default function UserDetails({ rawId }: { rawId: string }) {
	const userId = parseUserId(rawId)
	const [state, setState] = useState<DetailsState>(
		userId === null ? { status: "invalid_id" } : { status: "loading" },
	)
	const [pending, setPending] = useState<PendingAction | null>(null)
	const [busy, setBusy] = useState(false)
	const [notice, setNotice] = useState<Notice | null>(null)
	const actions = useRef(createUserEditActions(adminApi.accounts))
	const request = useRef<AbortController | null>(null)
	const mounted = useRef(true)
	const dialog = useRef<HTMLDialogElement>(null)

	const fetchDetails = useCallback(() => {
		if (userId === null) return
		request.current?.abort()
		const attempt = new AbortController()
		request.current = attempt
		void loadUserDetails(adminApi.accounts, userId, attempt.signal).then(
			(next) => {
				if (!attempt.signal.aborted) setState(next)
			},
			() => {
				// Aborted: a newer load or unmount owns the state.
			},
		)
	}, [userId])

	const reload = useCallback(() => {
		if (userId === null) return
		setState({ status: "loading" })
		fetchDetails()
	}, [fetchDetails, userId])

	useEffect(() => {
		mounted.current = true
		fetchDetails()
		return () => {
			mounted.current = false
			request.current?.abort()
		}
	}, [fetchDetails])

	function open(action: PendingAction) {
		if (!actions.current.request(action)) return
		setNotice(null)
		setPending(action)
		dialog.current?.showModal()
	}

	function cancel() {
		if (!actions.current.cancel()) return
		setPending(null)
		dialog.current?.close()
	}

	function confirm(event: FormEvent<HTMLFormElement>) {
		event.preventDefault()
		if (state.status !== "ready") return
		// A repeated submit while the original request runs is rejected here,
		// before any UI change; the dialog stays busy until that request ends.
		void submitConfirmation(actions.current, state.account, {
			onStart: () => setBusy(true),
			onSettled: settle,
		})
	}

	function settle(outcome: ActionOutcome) {
		if (!mounted.current) return
		setBusy(false)
		setPending(null)
		dialog.current?.close()

		const tone = outcome.status === "confirmed" ? "success" : "error"
		setNotice({ tone, text: outcome.message })
		switch (outcome.status) {
			case "confirmed":
			case "rejected":
				if (outcome.account) {
					const account = outcome.account
					const history =
						outcome.status === "confirmed" ? outcome.history : undefined
					setState((previous) =>
						previous.status === "ready"
							? history
								? { status: "ready", account, ...history }
								: { ...previous, account }
							: previous,
					)
				} else if (outcome.status === "confirmed") {
					reload()
				}
				break
			case "stale":
				reload()
				break
			case "missing":
				request.current?.abort()
				setState({ status: "missing" })
				break
		}
	}

	const description = pending ? describeAction(pending) : null

	return (
		<div className={`${users.users} ${styles.details}`}>
			<p className={admin.srOnly} role="status" aria-live="polite">
				{state.status === "loading" ? "Ładowanie danych konta…" : ""}
			</p>
			{notice && (
				<p
					className={`${admin.panel} ${styles.notice} ${
						notice.tone === "error" ? admin.alert : styles.success
					}`}
					role={notice.tone === "error" ? "alert" : "status"}
				>
					{notice.text}
				</p>
			)}
			<DetailsBody state={state} busy={busy} onRetry={reload} onAction={open} />

			<dialog
				ref={dialog}
				className={`${admin.panel} ${users.dialog}`}
				aria-labelledby="user-action-title"
				aria-describedby="user-action-body"
				onCancel={(event) => {
					event.preventDefault()
					cancel()
				}}
			>
				<h2 id="user-action-title" className={users.heading}>
					{description?.title}
				</h2>
				<div id="user-action-body">
					<p>{description?.body}</p>
					{pending?.kind === "permissions" &&
						pending.permissions.length > 0 && (
							<PermissionTags values={pending.permissions} />
						)}
				</div>
				<p role="status">{busy && "Wysyłanie żądania…"}</p>
				<form onSubmit={confirm} className={users.actions}>
					<button type="button" disabled={busy} onClick={cancel}>
						Anuluj
					</button>
					<button type="submit" className={users.primary} disabled={busy}>
						{description?.confirm}
					</button>
				</form>
			</dialog>
		</div>
	)
}

function DetailsBody({
	state,
	busy,
	onRetry,
	onAction,
}: {
	state: DetailsState
	busy: boolean
	onRetry: () => void
	onAction: (action: PendingAction) => void
}) {
	switch (state.status) {
		case "loading":
			return (
				<p className={`${admin.panel} ${admin.panelMuted}`} aria-busy="true">
					Ładowanie danych konta…
				</p>
			)
		case "invalid_id":
			return (
				<div className={`${admin.panel} ${admin.alert}`} role="alert">
					<p>Nieprawidłowy identyfikator konta.</p>
					<BackToList />
				</div>
			)
		case "missing":
			return (
				<div className={`${admin.panel} ${admin.alert}`} role="alert">
					<p>Konto nie istnieje.</p>
					<BackToList />
				</div>
			)
		case "error":
			return (
				<div className={`${admin.panel} ${admin.alert}`} role="alert">
					<p>Nie udało się pobrać danych konta. {state.message}</p>
					<button type="button" className={admin.guardAction} onClick={onRetry}>
						Spróbuj ponownie
					</button>
				</div>
			)
		case "ready":
			return (
				<>
					<AccountSection account={state.account} />
					<LoginAccessSection
						account={state.account}
						busy={busy}
						onAction={onAction}
					/>
					{permissionsKnown(state.account) ? (
						<PermissionsForm
							key={JSON.stringify(state.account.permissions)}
							current={state.account.permissions}
							busy={busy}
							onAction={onAction}
						/>
					) : (
						<PermissionsUnavailable busy={busy} onRetry={onRetry} />
					)}
					<LoginHistory
						logins={state.logins}
						error={state.loginsError}
						onRetry={onRetry}
					/>
					<section
						className={admin.panel}
						aria-labelledby="deactivation-heading"
					>
						<h2 id="deactivation-heading" className={users.heading}>
							Dezaktywacja konta
						</h2>
						<p className={styles.hint}>
							Dezaktywację wykonuje moduł kont. Sukces jest zgłaszany dopiero,
							gdy serwer potwierdzi identyfikator konta.
						</p>
						<div className={users.actions}>
							<button
								type="button"
								disabled={busy}
								onClick={() => onAction({ kind: "deactivate" })}
							>
								Dezaktywuj konto
							</button>
						</div>
					</section>
				</>
			)
	}
}

function BackToList() {
	return (
		<Link href={ADMIN_ROUTES.users} className={admin.guardAction}>
			Wróć do listy użytkowników
		</Link>
	)
}

function AccountSection({ account }: { account: AccountView }) {
	const fullName = [account.name, account.surname].filter(Boolean).join(" ")
	return (
		<section className={admin.panel} aria-labelledby="account-heading">
			<h2 id="account-heading" className={users.heading}>
				Dane konta
			</h2>
			<dl className={styles.facts}>
				<div>
					<dt>Identyfikator</dt>
					<dd>{account.id}</dd>
				</div>
				<div>
					<dt>Nazwa użytkownika</dt>
					<dd>{account.username}</dd>
				</div>
				<div>
					<dt>E-mail</dt>
					<dd>{account.email || "—"}</dd>
				</div>
				<div>
					<dt>Imię i nazwisko</dt>
					<dd>{fullName || "—"}</dd>
				</div>
				<div>
					<dt>Utworzono</dt>
					<dd>{formatTimestamp(account.createTimestamp)}</dd>
				</div>
				<div>
					<dt>Grupy</dt>
					<dd>{account.groups?.length ? account.groups.join(", ") : "—"}</dd>
				</div>
			</dl>
		</section>
	)
}

function LoginAccessSection({
	account,
	busy,
	onAction,
}: {
	account: AccountView
	busy: boolean
	onAction: (action: PendingAction) => void
}) {
	const { allowLogin } = account
	return (
		<section className={admin.panel} aria-labelledby="login-access-heading">
			<h2 id="login-access-heading" className={users.heading}>
				Blokada logowania
			</h2>
			<p className={styles.state}>
				Logowanie: <strong>{loginLabel(allowLogin)}</strong>
			</p>
			<div className={users.actions}>
				{allowLogin !== false && (
					<button
						type="button"
						disabled={busy}
						onClick={() => onAction({ kind: "lock" })}
					>
						Zablokuj logowanie
					</button>
				)}
				{allowLogin !== true && (
					<button
						type="button"
						disabled={busy}
						onClick={() => onAction({ kind: "unlock" })}
					>
						Odblokuj logowanie
					</button>
				)}
			</div>
		</section>
	)
}

/** Omitted permissions: no editor and no PATCH until the list is loaded. */
function PermissionsUnavailable({
	busy,
	onRetry,
}: {
	busy: boolean
	onRetry: () => void
}) {
	return (
		<section className={admin.panel} aria-labelledby="permissions-heading">
			<h2 id="permissions-heading" className={users.heading}>
				Uprawnienia
			</h2>
			<p className={styles.hint}>{PERMISSIONS_UNAVAILABLE}</p>
			<div className={users.actions}>
				<button type="button" disabled={busy} onClick={onRetry}>
					Wczytaj ponownie
				</button>
			</div>
		</section>
	)
}

function PermissionsForm({
	current,
	busy,
	onAction,
}: {
	current: string[]
	busy: boolean
	onAction: (action: PendingAction) => void
}) {
	// Entries are kept verbatim (no splitting or trimming), so values the
	// administrator did not touch are sent back exactly as received.
	const [draft, setDraft] = useState<string[]>(() => [...current])
	const [newValue, setNewValue] = useState("")
	const [error, setError] = useState("")
	const original = current
	const changed =
		draft.length !== original.length ||
		draft.some((value, index) => value !== original[index])

	function add() {
		const result = addPermission(draft, newValue)
		if (!result.ok) {
			setError(result.error)
			return
		}
		setError("")
		setDraft(result.list)
		setNewValue("")
	}

	function submit(event: FormEvent<HTMLFormElement>) {
		event.preventDefault()
		if (!changed) {
			setError("Uprawnienia nie zostały zmienione.")
			return
		}
		setError("")
		onAction({ kind: "permissions", permissions: [...draft] })
	}

	return (
		<section className={admin.panel} aria-labelledby="permissions-heading">
			<h2 id="permissions-heading" className={users.heading}>
				Uprawnienia
			</h2>
			{current.length ? (
				<PermissionTags values={current} label="Bieżące uprawnienia" />
			) : (
				<p className={styles.hint}>Konto nie ma przypisanych uprawnień.</p>
			)}
			<form onSubmit={submit} className={styles.form}>
				<fieldset className={styles.editor} disabled={busy}>
					<legend>Edycja uprawnień</legend>
					{draft.length ? (
						<ul className={styles.entries}>
							{draft.map((permission, index) => (
								<li key={`${index}:${permission}`}>
									<span className={styles.value}>{permission}</span>
									<button
										type="button"
										aria-label={`Usuń uprawnienie ${permission}`}
										onClick={() => {
											setError("")
											setDraft(removePermission(draft, index))
										}}
									>
										Usuń
									</button>
								</li>
							))}
						</ul>
					) : (
						<p className={styles.hint}>Lista uprawnień jest pusta.</p>
					)}
					<div className={styles.addRow}>
						<label>
							Nowe uprawnienie
							<input
								name="newPermission"
								value={newValue}
								autoComplete="off"
								aria-describedby={error ? "permissions-error" : undefined}
								onChange={(event) => setNewValue(event.target.value)}
								onKeyDown={(event) => {
									if (event.key === "Enter") {
										event.preventDefault()
										add()
									}
								}}
							/>
						</label>
						<button type="button" onClick={add}>
							Dodaj
						</button>
					</div>
				</fieldset>
				{error && (
					<p id="permissions-error" role="alert">
						{error}
					</p>
				)}
				<div className={users.actions}>
					<button
						type="button"
						disabled={busy || !changed}
						onClick={() => {
							setError("")
							setNewValue("")
							setDraft([...current])
						}}
					>
						Przywróć
					</button>
					<button type="submit" className={users.primary} disabled={busy}>
						Zapisz uprawnienia
					</button>
				</div>
			</form>
		</section>
	)
}

function PermissionTags({
	values,
	label,
}: {
	values: readonly string[]
	label?: string
}) {
	return (
		<ul className={styles.tags} aria-label={label}>
			{values.map((permission, index) => (
				<li key={`${index}:${permission}`} className={styles.value}>
					{permission}
				</li>
			))}
		</ul>
	)
}

function LoginHistory({
	logins,
	error,
	onRetry,
}: {
	logins: LoginEntryDto[] | null
	error?: string
	onRetry: () => void
}) {
	return (
		<section className={admin.panel} aria-labelledby="logins-heading">
			<h2 id="logins-heading" className={users.heading}>
				Historia logowań
			</h2>
			{logins === null ? (
				<div role="alert">
					<p>Nie udało się pobrać historii logowań. {error}</p>
					<button type="button" className={admin.guardAction} onClick={onRetry}>
						Spróbuj ponownie
					</button>
				</div>
			) : logins.length === 0 ? (
				<p className={styles.hint}>Brak zarejestrowanych logowań.</p>
			) : (
				<div
					className={users.tableScroll}
					role="region"
					aria-labelledby="logins-heading"
					tabIndex={0}
				>
					<table className={users.table}>
						<thead>
							<tr>
								<th scope="col">Data</th>
								<th scope="col">Metoda</th>
								<th scope="col">Wynik</th>
							</tr>
						</thead>
						<tbody>
							{logins.map((entry, index) => (
								<tr key={index}>
									<td>{formatTimestamp(entry.timestamp)}</td>
									<td>{entry.method || "—"}</td>
									<td>
										{entry.success === undefined
											? "—"
											: entry.success
												? "Udane"
												: "Nieudane"}
									</td>
								</tr>
							))}
						</tbody>
					</table>
				</div>
			)}
		</section>
	)
}
