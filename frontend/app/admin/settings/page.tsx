import type { Metadata } from "next"
import PageHeader from "../_components/PageHeader"

export const metadata: Metadata = { title: "Ustawienia" }

/** `SettingsPage` — `/admin/settings` (system configuration). */
export default function SettingsPage() {
	return (
		<PageHeader
			title="Ustawienia systemu"
			description="Rejestracja nowych kont, domyślny limit miejsc i maksymalna liczba prób logowania."
		/>
	)
}
