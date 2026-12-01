import type { ReactNode } from "react"
import styles from "../admin.module.css"

interface PageHeaderProps {
	title: string
	description?: string
	actions?: ReactNode
}

export default function PageHeader({
	title,
	description,
	actions,
}: PageHeaderProps) {
	return (
		<header className={styles.pageHeader}>
			<div>
				<h1 className={styles.pageTitle}>{title}</h1>
				{description ? (
					<p className={styles.pageDescription}>{description}</p>
				) : null}
			</div>
			{actions ? <div className={styles.pageActions}>{actions}</div> : null}
		</header>
	)
}
