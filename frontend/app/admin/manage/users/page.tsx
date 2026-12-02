import type { Metadata } from "next"
import PageHeader from "../../_components/PageHeader"
import UsersList from "./UsersList"

export const metadata: Metadata = { title: "Użytkownicy" }

/** `UsersPage` — `/admin/manage/users` (accounts, Module 3). */
export default function UsersPage() {
	return (
		<>
			<PageHeader
				title="Użytkownicy"
				description="Konta systemu z filtrowaniem i stronicowaniem po stronie serwera oraz zbiorczą dezaktywacją."
			/>
			<UsersList />
		</>
	)
}
