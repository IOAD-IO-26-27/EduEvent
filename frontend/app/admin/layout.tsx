import type { Metadata } from "next"
import AdminNav from "./_components/AdminNav"
import styles from "./admin.module.css"

export const metadata: Metadata = {
	title: {
		template: "%s · Panel administratora · EduEvent",
		default: "Panel administratora · EduEvent",
	},
	robots: { index: false, follow: false },
}

/**
 * `AdminLayout` (deck slide 9): isolated shell of the admin panel with its own
 * navigation, separate from the M2 user-facing views. Access control
 * (`AdminGuard`, Issue section 2) is composed here in a later section.
 */
export default function AdminLayout({ children }: LayoutProps<"/admin">) {
	return (
		<div className={styles.shell} lang="pl">
			<a href="#admin-main" className={styles.skipLink}>
				Przejdź do treści
			</a>
			<aside className={styles.sidebar}>
				<div className={styles.brand}>
					<span className={styles.brandName}>EduEvent</span>
					<span className={styles.brandTag}>Panel administratora</span>
				</div>
				<AdminNav />
			</aside>
			<main id="admin-main" tabIndex={-1} className={styles.main}>
				{children}
			</main>
		</div>
	)
}
