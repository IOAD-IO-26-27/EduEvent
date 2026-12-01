import type { Metadata } from "next"
import AdminGuard from "./_components/AdminGuard"
import AdminNav from "./_components/AdminNav"
import styles from "./admin.module.css"

export const metadata: Metadata = {
	title: {
		template: "%s · Panel administratora · EduEvent",
		default: "Panel administratora · EduEvent",
	},
	robots: { index: false, follow: false },
}

export default function AdminLayout({ children }: LayoutProps<"/admin">) {
	return (
		<AdminGuard>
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
		</AdminGuard>
	)
}
