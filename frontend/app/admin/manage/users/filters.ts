import { PAGE_SIZE_DEFAULT } from "../../_lib/api/accounts"
import type { AdminUserListQuery } from "../../_lib/api/types"

export const initialQuery = { page: 1, size: PAGE_SIZE_DEFAULT }

export const dateRanges = [
	["Utworzenie konta", "startCreateDate", "endCreateDate"],
	["Dezaktywacja konta", "startDeactivationDate", "endDeactivationDate"],
	["Ostatnia aktywność", "startLastActivityDate", "endLastActivityDate"],
] as const

export function readUserFilters(
	fields: FormData,
): Omit<AdminUserListQuery, "page" | "size"> {
	const read = (key: string) => String(fields.get(key) ?? "").trim()
	const loginDisabled = read("loginDisabled")
	const permissions = read("permissions")
		.split(",")
		.map((permission) => permission.trim())
		.filter(Boolean)
	const query: AdminUserListQuery = {
		username: read("username") || undefined,
		name: read("name") || undefined,
		surname: read("surname") || undefined,
		loginDisabled: loginDisabled ? loginDisabled === "true" : undefined,
		permissions: permissions.length ? [...new Set(permissions)] : undefined,
	}

	for (const [label, startKey, endKey] of dateRanges) {
		const start = read(startKey)
		const end = read(endKey)
		const from = start ? Date.parse(start) : undefined
		const to = end ? Date.parse(end) : undefined
		if (
			Number.isNaN(from) ||
			Number.isNaN(to) ||
			(from !== undefined && to !== undefined && from >= to)
		) {
			throw new RangeError(`${label}: podaj poprawny zakres dat.`)
		}
		query[startKey] = from
		query[endKey] = to
	}
	return query
}
