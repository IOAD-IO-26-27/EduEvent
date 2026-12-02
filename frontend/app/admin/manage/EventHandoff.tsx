"use client"

import { useRouter } from "next/navigation"
import { type FormEvent } from "react"
import { eventEditPath } from "../_lib/routes"
import styles from "../admin.module.css"
import manage from "./manage.module.css"

export default function EventHandoff() {
	const router = useRouter()

	function openEvent(event: FormEvent<HTMLFormElement>) {
		event.preventDefault()
		const input = event.currentTarget.elements.namedItem("eventId")
		if (!(input instanceof HTMLInputElement)) return
		const id = input.value.trim()
		if (!id || id === "." || id === ".." || !id.isWellFormed()) {
			input.setCustomValidity("Podaj prawidłowy identyfikator wydarzenia.")
			input.reportValidity()
			return
		}
		router.push(eventEditPath(id))
	}

	return (
		<section
			className={`${styles.panel} ${manage.handoff}`}
			aria-labelledby="event-handoff-heading"
		>
			<h2 id="event-handoff-heading" className={manage.heading}>
				Edycja i usuwanie wydarzeń
			</h2>
			<p>Otwórz wydarzenie w części użytkownika, aby je edytować lub usunąć.</p>
			<form className={manage.form} onSubmit={openEvent}>
				<label>
					Identyfikator wydarzenia
					<input
						name="eventId"
						required
						onChange={(event) => event.target.setCustomValidity("")}
					/>
				</label>
				<button type="submit">Przejdź do wydarzenia</button>
			</form>
		</section>
	)
}
