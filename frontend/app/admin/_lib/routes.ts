/**
 * Route map of the M1 administration panel (Issue #1, section 1; deck slides 3, 9).
 * The panel owns exactly six routes. Login and event editing belong to M2.
 */

export const ADMIN_ROUTES = {
	dashboard: "/admin",
	manage: "/admin/manage",
	users: "/admin/manage/users",
	reports: "/admin/reports",
	settings: "/admin/settings",
} as const

/** `/admin/manage/users/[id]` — `UserEditPage`. */
export function userEditPath(userId: string | number): string {
	return `${ADMIN_ROUTES.users}/${encodeURIComponent(String(userId))}`
}

/** M2 boundaries used by the panel (shared session login, event editing). */
export const M2_ROUTES = {
	login: "/login",
} as const

export function eventEditPath(eventId: string | number): string {
	return `/event/${encodeURIComponent(String(eventId))}/edit`
}

export interface AdminNavItem {
	href: string
	label: string
	/** When true, also active on nested routes (e.g. user details). */
	matchNested: boolean
}

export const ADMIN_NAV_ITEMS: readonly AdminNavItem[] = [
	{ href: ADMIN_ROUTES.dashboard, label: "Pulpit", matchNested: false },
	{ href: ADMIN_ROUTES.users, label: "Użytkownicy", matchNested: true },
	{ href: ADMIN_ROUTES.manage, label: "Kategorie", matchNested: false },
	{ href: ADMIN_ROUTES.reports, label: "Raporty", matchNested: true },
	{ href: ADMIN_ROUTES.settings, label: "Ustawienia", matchNested: true },
]

function normalizePath(pathname: string): string {
	const trimmed = pathname.replace(/\/+$/, "")
	return trimmed === "" ? "/" : trimmed
}

export function isNavItemActive(
	pathname: string | null,
	item: AdminNavItem,
): boolean {
	if (!pathname) return false
	const path = normalizePath(pathname)
	if (path === item.href) return true
	return item.matchNested && path.startsWith(`${item.href}/`)
}
