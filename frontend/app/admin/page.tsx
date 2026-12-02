import type { Metadata } from "next"
import Link from "next/link"
import DashboardMetrics from "./_components/DashboardMetrics"
import PageHeader from "./_components/PageHeader"
import { ADMIN_ROUTES } from "./_lib/routes"
import styles from "./admin.module.css"

export const metadata: Metadata = { title: "Pulpit" }

const QUICK_LINKS = [
	{
		href: ADMIN_ROUTES.users,
		title: "Użytkownicy",
		text: "Konta, uprawnienia, blokady i dezaktywacja.",
	},
	{
		href: ADMIN_ROUTES.manage,
		title: "Kategorie wydarzeń",
		text: "Dodawanie i usuwanie kategorii.",
	},
	{
		href: ADMIN_ROUTES.reports,
		title: "Raporty",
		text: "Zestawienia systemowe i eksport CSV/PDF.",
	},
	{
		href: ADMIN_ROUTES.settings,
		title: "Ustawienia",
		text: "Rejestracja, limity miejsc i prób logowania.",
	},
] as const

/** `DashboardPage` — `/admin`. */
export default function DashboardPage() {
	return (
		<>
			<PageHeader
				title="Pulpit"
				description="Przegląd systemu EduEvent i szybkie przejścia do sekcji panelu."
			/>
			<DashboardMetrics />
			<h2 className={styles.sectionTitle}>Sekcje panelu</h2>
			<ul className={styles.quickLinks}>
				{QUICK_LINKS.map((link) => (
					<li key={link.href}>
						<Link href={link.href} className={styles.quickLink}>
							<span className={styles.quickLinkTitle}>{link.title}</span>
							<span className={styles.quickLinkText}>{link.text}</span>
						</Link>
					</li>
				))}
			</ul>
		</>
	)
}
