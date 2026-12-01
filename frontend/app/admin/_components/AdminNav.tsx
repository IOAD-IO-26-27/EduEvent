"use client"

import Link from "next/link"
import { usePathname } from "next/navigation"
import { ADMIN_NAV_ITEMS, isNavItemActive } from "../_lib/routes"
import styles from "../admin.module.css"

const ACTIVE_LINK_CLASS = `${styles.navLink} ${styles.navLinkActive}`

export default function AdminNav() {
	const pathname = usePathname()

	return (
		<nav aria-label="Nawigacja panelu administratora" className={styles.nav}>
			<ul className={styles.navList}>
				{ADMIN_NAV_ITEMS.map((item) => {
					const active = isNavItemActive(pathname, item)
					return (
						<li key={item.href}>
							<Link
								href={item.href}
								className={active ? ACTIVE_LINK_CLASS : styles.navLink}
								aria-current={active ? "page" : undefined}
							>
								{item.label}
							</Link>
						</li>
					)
				})}
			</ul>
		</nav>
	)
}
