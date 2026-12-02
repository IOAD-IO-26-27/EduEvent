import type { Metadata } from "next"
import Link from "next/link"
import PageHeader from "../../../_components/PageHeader"
import { ADMIN_ROUTES } from "../../../_lib/routes"
import styles from "../../../admin.module.css"
import UserDetails from "./UserDetails"

export const metadata: Metadata = { title: "Szczegóły konta" }

/** `UserEditPage` — `/admin/manage/users/[id]` (account details, Module 3). */
export default async function UserEditPage({
	params,
}: PageProps<"/admin/manage/users/[id]">) {
	const { id: userId } = await params

	return (
		<>
			<Link href={ADMIN_ROUTES.users} className={styles.backLink}>
				← Wróć do listy użytkowników
			</Link>
			<PageHeader
				title="Szczegóły konta"
				description="Dane konta, uprawnienia, blokada logowania, dezaktywacja i historia logowań."
			/>
			<UserDetails rawId={userId} />
		</>
	)
}
