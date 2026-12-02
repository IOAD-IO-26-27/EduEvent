import { describe, expect, test } from "bun:test"
import { existsSync } from "node:fs"
import { fileURLToPath } from "node:url"
import {
	ADMIN_NAV_ITEMS,
	ADMIN_ROUTES,
	M2_ROUTES,
	eventEditPath,
	isNavItemActive,
	userEditPath,
} from "../_lib/routes"

function adminFile(relative: string): string {
	return fileURLToPath(new URL(`../${relative}`, import.meta.url))
}

describe("admin route structure", () => {
	test("all six Issue routes have a page file under app/admin", () => {
		for (const file of [
			"page.tsx",
			"manage/page.tsx",
			"manage/users/page.tsx",
			"manage/users/[id]/page.tsx",
			"reports/page.tsx",
			"settings/page.tsx",
		]) {
			expect(existsSync(adminFile(file))).toBe(true)
		}
	})

	test("panel has its own layout", () => {
		expect(existsSync(adminFile("layout.tsx"))).toBe(true)
	})

	test("route constants match the Issue paths", () => {
		const expected = [
			"/admin",
			"/admin/manage",
			"/admin/manage/users",
			"/admin/reports",
			"/admin/settings",
		]
		expect(Object.values(ADMIN_ROUTES).sort()).toEqual(expected.sort())
		expect(userEditPath(42)).toBe("/admin/manage/users/42")
		expect(userEditPath("a/b")).toBe("/admin/manage/users/a%2Fb")
	})

	test("M2 boundaries point to shared login and event editing", () => {
		expect(M2_ROUTES.login).toBe("/login")
		expect(eventEditPath(7)).toBe("/event/7/edit")
		expect(eventEditPath("a/b?#")).toBe("/event/a%2Fb%3F%23/edit")
	})
})

describe("navigation active state", () => {
	const item = (href: string) => ADMIN_NAV_ITEMS.find((i) => i.href === href)!
	const dashboard = item("/admin")
	const users = item("/admin/manage/users")
	const manage = item("/admin/manage")

	test("every navigation target is a panel route", () => {
		const routes: string[] = Object.values(ADMIN_ROUTES)
		for (const nav of ADMIN_NAV_ITEMS) {
			expect(routes).toContain(nav.href)
		}
	})

	test("dashboard is active only on /admin", () => {
		expect(isNavItemActive("/admin", dashboard)).toBe(true)
		expect(isNavItemActive("/admin/", dashboard)).toBe(true)
		expect(isNavItemActive("/admin/reports", dashboard)).toBe(false)
	})

	test("users item covers user details; categories item does not", () => {
		const details = "/admin/manage/users/5"
		expect(isNavItemActive(details, users)).toBe(true)
		expect(isNavItemActive(details, manage)).toBe(false)
		expect(isNavItemActive("/admin/manage", manage)).toBe(true)
	})

	test("null pathname activates nothing", () => {
		expect(isNavItemActive(null, dashboard)).toBe(false)
	})
})
