"use client"

import { useEffect, useRef, useState, type FormEvent } from "react"
import { adminApi, type CategoryNamesDto } from "../_lib/api"
import { changeCategory, type CategoryAction } from "../_lib/categories"
import styles from "../admin.module.css"
import manage from "./manage.module.css"

type Feedback = { message: string; error?: boolean }

export default function Categories() {
	const [categories, setCategories] = useState<CategoryNamesDto | null>(null)
	const [loadError, setLoadError] = useState(false)
	const [name, setName] = useState("")
	const [invalid, setInvalid] = useState(false)
	const [feedback, setFeedback] = useState<Feedback | null>(null)
	const [busy, setBusy] = useState(false)
	const [attempt, setAttempt] = useState(0)
	const lifetime = useRef<AbortController | null>(null)
	const pending = useRef(false)
	const input = useRef<HTMLInputElement>(null)

	useEffect(() => {
		const controller = new AbortController()
		lifetime.current = controller
		void adminApi.events.listCategories(controller.signal).then(
			(items) => {
				if (!controller.signal.aborted) setCategories(items)
			},
			() => {
				if (!controller.signal.aborted) setLoadError(true)
			},
		)
		return () => controller.abort()
	}, [attempt])

	useEffect(() => {
		if (invalid && !busy) input.current?.focus()
	}, [invalid, busy])

	async function mutate(action: CategoryAction) {
		const signal = lifetime.current?.signal
		if (!signal || signal.aborted || pending.current) return
		pending.current = true
		setBusy(true)
		try {
			const result = await changeCategory(adminApi.events, action, signal)
			if (signal.aborted || result.status === "cancelled") return

			setFeedback({
				message: result.message,
				error: result.status !== "success",
			})
			setInvalid(result.status === "invalid")
			if (result.status === "invalid") return
			if (result.categories !== undefined) {
				setCategories(result.categories)
				setLoadError(result.categories === null)
			}
			if (action.type === "add" && result.status === "success") setName("")
		} finally {
			pending.current = false
			if (!signal.aborted) setBusy(false)
		}
	}

	function addCategory(event: FormEvent<HTMLFormElement>) {
		event.preventDefault()
		if (categories) void mutate({ type: "add", name, categories })
	}

	function deleteCategory(category: string) {
		void mutate({
			type: "delete",
			name: category,
			confirm: () => window.confirm(`Usunąć kategorię „${category}”?`),
		})
	}

	return (
		<section className={styles.panel} aria-labelledby="categories-heading">
			<h2 id="categories-heading" className={manage.heading}>
				Lista kategorii
			</h2>
			<form className={manage.form} onSubmit={addCategory}>
				<label>
					Nazwa kategorii
					<input
						ref={input}
						value={name}
						onChange={(event) => {
							setName(event.target.value)
							if (invalid) {
								setInvalid(false)
								setFeedback(null)
							}
						}}
						aria-invalid={invalid}
						aria-required="true"
						aria-describedby={invalid ? "category-feedback" : undefined}
						disabled={!categories || busy}
					/>
				</label>
				<button type="submit" disabled={!categories || busy}>
					Dodaj kategorię
				</button>
			</form>
			{feedback && (
				<p id="category-feedback" role={feedback.error ? "alert" : "status"}>
					{feedback.message}
				</p>
			)}
			{busy && <p role="status">Zapisywanie zmian…</p>}
			{loadError ? (
				<>
					<p role="alert">Nie udało się pobrać aktualnej listy kategorii.</p>
					<button
						type="button"
						className={manage.retry}
						onClick={() => {
							setLoadError(false)
							setAttempt((current) => current + 1)
						}}
					>
						Spróbuj ponownie
					</button>
				</>
			) : categories === null ? (
				<p role="status">Pobieranie kategorii…</p>
			) : categories.length === 0 ? (
				<p>Brak kategorii.</p>
			) : (
				<ul className={manage.list}>
					{categories.map((category) => (
						<li key={category}>
							<span>{category}</span>
							<button
								type="button"
								aria-label={`Usuń kategorię ${category}`}
								disabled={busy}
								onClick={() => deleteCategory(category)}
							>
								Usuń
							</button>
						</li>
					))}
				</ul>
			)}
		</section>
	)
}
