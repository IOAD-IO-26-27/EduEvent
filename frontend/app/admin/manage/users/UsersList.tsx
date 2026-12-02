"use client"

import Link from "next/link"
import { useCallback, useEffect, useRef, useState, type FormEvent } from "react"
import { adminApi, isApiError, type AdminUserListItemDto } from "../../_lib/api"
import {
	assertPaging,
	PAGE_SIZE_MAX,
	PAGE_SIZE_MIN,
} from "../../_lib/api/accounts"
import { userEditPath } from "../../_lib/routes"
import admin from "../../admin.module.css"
import { dateRanges, initialQuery, readUserFilters } from "./filters"
import styles from "./users.module.css"

type UsersQuery = ReturnType<typeof readUserFilters> & typeof initialQuery
type ListState =
	| { status: "loading" }
	| { status: "error"; message: string }
	| { status: "ready"; users: AdminUserListItemDto[] }

function loginStatus(allowLogin?: boolean) {
	if (allowLogin === undefined) return "Brak danych"
	return allowLogin ? "Dozwolone" : "Zablokowane"
}

export default function UsersList() {
	const [query, setQuery] = useState<UsersQuery>(initialQuery)
	const [state, setState] = useState<ListState>({ status: "loading" })
	const [selected, setSelected] = useState<Set<number>>(new Set())
	const [filterError, setFilterError] = useState("")
	const [deactivationResult, setDeactivationResult] = useState("")
	const [deactivationError, setDeactivationError] = useState("")
	const [deactivating, setDeactivating] = useState(false)
	const request = useRef<AbortController | null>(null)
	const deactivation = useRef<AbortController | null>(null)
	const confirmation = useRef<HTMLDialogElement>(null)

	const load = useCallback((next: UsersQuery) => {
		request.current?.abort()
		const attempt = new AbortController()
		request.current = attempt
		void adminApi.accounts.listUsers(next, attempt.signal).then(
			(users) => {
				if (!attempt.signal.aborted) setState({ status: "ready", users })
			},
			(error: unknown) => {
				if (attempt.signal.aborted) return
				setState({
					status: "error",
					message: isApiError(error) ? error.message : "Spróbuj ponownie.",
				})
			},
		)
	}, [])

	useEffect(() => {
		load(initialQuery)
		return () => {
			request.current?.abort()
			deactivation.current?.abort()
		}
	}, [load])

	function changeQuery(next: UsersQuery) {
		setQuery(next)
		setSelected(new Set())
		setState({ status: "loading" })
		load(next)
	}

	function applyFilters(event: FormEvent<HTMLFormElement>) {
		event.preventDefault()
		const fields = new FormData(event.currentTarget)
		try {
			const next = {
				...readUserFilters(fields),
				page: 1,
				size: Number(fields.get("size")),
			}
			assertPaging(next)
			changeQuery(next)
			setFilterError("")
		} catch (error) {
			if (!(error instanceof RangeError)) throw error
			setFilterError(error.message)
		}
	}

	function toggle(userId: number, checked: boolean) {
		setSelected((previous) => {
			const next = new Set(previous)
			if (checked) next.add(userId)
			else next.delete(userId)
			return next
		})
	}

	async function deactivateSelected(event: FormEvent<HTMLFormElement>) {
		event.preventDefault()
		if (!selected.size || deactivation.current) return

		const ids = [...selected]
		const attempt = new AbortController()
		deactivation.current = attempt
		setDeactivating(true)
		setDeactivationResult("")
		setDeactivationError("")
		try {
			const returned = await adminApi.accounts.deactivateUsers(
				ids,
				attempt.signal,
			)
			if (attempt.signal.aborted) return

			const confirmed = new Set(returned)
			const completed = ids.filter((id) => confirmed.has(id)).length
			setDeactivationResult(
				`Dezaktywowano konta: ${completed} z ${ids.length}.` +
					(completed < ids.length
						? ` Bez potwierdzenia dezaktywacji: ${ids.length - completed}.`
						: ""),
			)
			changeQuery(query)
		} catch (error) {
			if (attempt.signal.aborted) return
			const detail = isApiError(error) ? ` ${error.message}` : ""
			setDeactivationError(`Nie udało się potwierdzić dezaktywacji.${detail}`)
		} finally {
			deactivation.current = null
			if (!attempt.signal.aborted) {
				setDeactivating(false)
				confirmation.current?.close()
			}
		}
	}

	const users = state.status === "ready" ? state.users : []
	const loading = state.status === "loading"

	return (
		<div className={styles.users}>
			<form
				className={admin.panel}
				onSubmit={applyFilters}
				onReset={() => {
					setFilterError("")
					changeQuery(initialQuery)
				}}
			>
				<h2 className={styles.heading}>Filtry</h2>
				<div className={styles.fields}>
					<label>
						Nazwa użytkownika
						<input name="username" />
					</label>
					<label>
						Imię
						<input name="name" />
					</label>
					<label>
						Nazwisko
						<input name="surname" />
					</label>
					<label>
						Logowanie
						<select name="loginDisabled">
							<option value="">Dowolny status</option>
							<option value="true">Zablokowane</option>
							<option value="false">Dozwolone</option>
						</select>
					</label>
					<label>
						Uprawnienia (oddziel przecinkami)
						<input name="permissions" />
					</label>
					<label>
						Konta na stronę
						<input
							name="size"
							type="number"
							min={PAGE_SIZE_MIN}
							max={PAGE_SIZE_MAX}
							defaultValue={initialQuery.size}
							required
						/>
					</label>
				</div>
				<details className={styles.dates}>
					<summary>Zakresy dat</summary>
					<div className={styles.fields}>
						{dateRanges.map(([label, start, end]) => (
							<fieldset key={start} className={styles.range}>
								<legend>{label}</legend>
								<label>
									Od
									<input type="datetime-local" name={start} />
								</label>
								<label>
									Do
									<input type="datetime-local" name={end} />
								</label>
							</fieldset>
						))}
					</div>
				</details>
				{filterError && <p role="alert">{filterError}</p>}
				<div className={styles.actions}>
					<button type="submit" className={styles.primary}>
						Zastosuj
					</button>
					<button type="reset">Wyczyść</button>
				</div>
			</form>

			<section className={admin.panel} aria-labelledby="accounts-heading">
				<div className={styles.toolbar}>
					<h2 id="accounts-heading" className={styles.heading}>
						Lista kont
					</h2>
					<div className={styles.actions}>
						<button
							type="button"
							disabled={loading}
							onClick={() => changeQuery(query)}
						>
							Odśwież
						</button>
						<button
							type="button"
							disabled={!selected.size}
							onClick={() => confirmation.current?.showModal()}
						>
							Dezaktywuj zaznaczone
						</button>
					</div>
				</div>
				<p className={styles.status} role="status">
					{loading && "Ładowanie kont…"}
					{state.status === "ready" &&
						(users.length
							? `Konta na stronie: ${users.length}. Zaznaczone: ${selected.size}.`
							: "Brak kont na tej stronie.")}
				</p>
				{state.status === "error" && (
					<p role="alert">Nie udało się pobrać kont. {state.message}</p>
				)}
				<p aria-atomic="true" role="status">
					{deactivationResult}
				</p>
				{deactivationError && <p role="alert">{deactivationError}</p>}
				{users.length > 0 && (
					<div
						className={styles.tableScroll}
						role="region"
						aria-labelledby="accounts-heading"
						tabIndex={0}
					>
						<table className={styles.table}>
							<thead>
								<tr>
									<th scope="col">
										<input
											type="checkbox"
											aria-label="Zaznacz wszystkie konta na tej stronie"
											checked={selected.size === users.length}
											ref={(input) => {
												if (input)
													input.indeterminate =
														selected.size > 0 && selected.size < users.length
											}}
											onChange={(event) =>
												setSelected(
													new Set(
														event.target.checked
															? users.map((user) => user.userId)
															: [],
													),
												)
											}
										/>
									</th>
									<th scope="col">Użytkownik</th>
									<th scope="col">Imię i nazwisko</th>
									<th scope="col">E-mail</th>
									<th scope="col">Logowanie</th>
									<th scope="col">Dezaktywacja</th>
								</tr>
							</thead>
							<tbody>
								{users.map((user) => (
									<tr key={user.userId}>
										<td>
											<input
												type="checkbox"
												aria-label={`Zaznacz konto ${user.username}`}
												checked={selected.has(user.userId)}
												onChange={(event) =>
													toggle(user.userId, event.target.checked)
												}
											/>
										</td>
										<th scope="row">
											<Link href={userEditPath(user.userId)}>
												{user.username}
											</Link>
										</th>
										<td>
											{[user.name, user.surname].filter(Boolean).join(" ") ||
												"—"}
										</td>
										<td>{user.email || "—"}</td>
										<td>{loginStatus(user.allowLogin)}</td>
										<td>
											{user.deactivateTimestamp == null
												? "Aktywne"
												: new Date(user.deactivateTimestamp).toLocaleString(
														"pl-PL",
													)}
										</td>
									</tr>
								))}
							</tbody>
						</table>
					</div>
				)}
				<nav className={styles.actions} aria-label="Stronicowanie listy kont">
					<button
						type="button"
						disabled={loading || query.page === 1}
						onClick={() => changeQuery({ ...query, page: query.page - 1 })}
					>
						Poprzednia
					</button>
					<span>Strona {query.page}</span>
					<button
						type="button"
						disabled={state.status !== "ready" || users.length < query.size}
						onClick={() => changeQuery({ ...query, page: query.page + 1 })}
					>
						Następna
					</button>
				</nav>
			</section>

			<dialog
				ref={confirmation}
				className={`${admin.panel} ${styles.dialog}`}
				aria-labelledby="deactivation-title"
				aria-describedby="deactivation-status"
				onCancel={(event) => {
					if (deactivation.current) event.preventDefault()
				}}
			>
				<h2 id="deactivation-title" className={styles.heading}>
					Potwierdzenie dezaktywacji
				</h2>
				<p id="deactivation-status">
					Liczba kont do dezaktywacji: {selected.size}.
				</p>
				<p role="status">{deactivating && "Dezaktywowanie kont…"}</p>
				<form onSubmit={deactivateSelected} className={styles.actions}>
					<button
						type="button"
						disabled={deactivating}
						onClick={() => confirmation.current?.close()}
					>
						Anuluj
					</button>
					<button type="submit" disabled={deactivating}>
						Potwierdź dezaktywację
					</button>
				</form>
			</dialog>
		</div>
	)
}
