import type { Metadata } from "next"
import PageHeader from "../_components/PageHeader"

export const metadata: Metadata = { title: "Kategorie wydarzeń" }

/** `ManagePage` — `/admin/manage` (event categories, Module 4). */
export default function ManagePage() {
	return (
		<PageHeader
			title="Kategorie wydarzeń"
			description="Lista, dodawanie i usuwanie kategorii wydarzeń. Edycja i usuwanie samych wydarzeń odbywa się w części użytkownika."
		/>
	)
}
