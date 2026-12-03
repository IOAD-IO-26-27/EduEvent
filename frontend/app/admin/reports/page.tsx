import type { Metadata } from "next"
import PageHeader from "../_components/PageHeader"
import ReportsView from "./ReportsView"

export const metadata: Metadata = { title: "Raporty" }

/** `ReportsPage` — `/admin/reports` (system reports, Module 6). */
export default function ReportsPage() {
	return (
		<>
			<PageHeader
				title="Raporty"
				description="Zestawienie systemowe z opcjonalnym zakresem dat oraz eksport do plików CSV i PDF."
			/>
			<ReportsView />
		</>
	)
}
