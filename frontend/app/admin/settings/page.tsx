import type { Metadata } from "next"
import PageHeader from "../_components/PageHeader"
import SettingsView from "./SettingsView"

export const metadata: Metadata = { title: "Ustawienia" }

/** `SettingsPage` — `/admin/settings` (system configuration). */
export default function SettingsPage() {
	return (
		<>
			<PageHeader title="Ustawienia systemu" />
			<SettingsView />
		</>
	)
}
