"use client"

import { useEffect, useRef, useState, type FormEvent } from "react"
import { adminApi, isApiError, type SystemSettingsDto } from "../_lib/api"
import styles from "../admin.module.css"
import { numericFields, readSettingsPatch } from "./form"
import settingsStyles from "./settings.module.css"

type SettingsLoad =
	| { status: "loading" }
	| { status: "error"; message: string }
	| { status: "ready"; settings: SystemSettingsDto }

export default function SettingsView() {
	const [load, setLoad] = useState<SettingsLoad>({ status: "loading" })
	const [attempt, setAttempt] = useState(0)

	useEffect(() => {
		const controller = new AbortController()
		void adminApi.settings.getSettings(controller.signal).then(
			(settings) => {
				if (!controller.signal.aborted) setLoad({ status: "ready", settings })
			},
			(error: unknown) => {
				if (controller.signal.aborted) return
				setLoad({
					status: "error",
					message: isApiError(error)
						? `Nie udało się pobrać ustawień. ${error.message}`
						: "Nie udało się odczytać ustawień z odpowiedzi serwera.",
				})
			},
		)
		return () => controller.abort()
	}, [attempt])

	return (
		<div className={`${styles.panel} ${settingsStyles.panel}`}>
			{load.status === "loading" && <p role="status">Pobieranie ustawień…</p>}
			{load.status === "error" && (
				<>
					<p role="alert">{load.message}</p>
					<button
						type="button"
						onClick={() => {
							setLoad({ status: "loading" })
							setAttempt((current) => current + 1)
						}}
					>
						Spróbuj ponownie
					</button>
				</>
			)}
			{load.status === "ready" && <SettingsForm initial={load.settings} />}
		</div>
	)
}

function SettingsForm({ initial }: { initial: SystemSettingsDto }) {
	const [saved, setSaved] = useState(initial)
	const [saving, setSaving] = useState(false)
	const [status, setStatus] = useState("")
	const [error, setError] = useState("")
	const pending = useRef(false)

	async function save(event: FormEvent<HTMLFormElement>) {
		event.preventDefault()
		if (pending.current) return
		setError("")
		setStatus("")
		pending.current = true
		try {
			const patch = readSettingsPatch(new FormData(event.currentTarget), saved)
			if (Object.keys(patch).length === 0) {
				setStatus("Brak zmian do zapisania.")
				return
			}
			setSaving(true)
			await adminApi.settings.updateSettings(patch)
			setSaved({ ...saved, ...patch })
			setStatus("Zapisano ustawienia systemu.")
		} catch (error) {
			if (error instanceof RangeError) {
				setError(error.message)
			} else {
				setError(
					isApiError(error)
						? `Nie udało się zapisać ustawień. ${error.message}`
						: "Nie udało się zapisać ustawień.",
				)
			}
		} finally {
			pending.current = false
			setSaving(false)
		}
	}

	return (
		<form
			aria-label="Ustawienia systemu"
			onSubmit={save}
			onChange={() => {
				setStatus("")
				setError("")
			}}
		>
			<fieldset disabled={saving} className={settingsStyles.fields}>
				<label>
					Rejestracja nowych kont
					<select
						name="registrationEnabled"
						defaultValue={String(initial.registrationEnabled ?? "")}
					>
						<option
							value=""
							disabled={saved.registrationEnabled !== undefined}
						>
							Nie ustawiono
						</option>
						<option value="true">Włączona</option>
						<option value="false">Wyłączona</option>
					</select>
				</label>
				{numericFields.map(([key, label]) => (
					<label key={key}>
						{label}
						<input
							type="number"
							step="any"
							name={key}
							defaultValue={initial[key]}
							required={saved[key] !== undefined}
						/>
					</label>
				))}
				<button type="submit">
					{saving ? "Zapisywanie…" : "Zapisz zmiany"}
				</button>
			</fieldset>
			<p role="status">{saving ? "Zapisywanie ustawień…" : status}</p>
			<p role="alert">{error}</p>
		</form>
	)
}
