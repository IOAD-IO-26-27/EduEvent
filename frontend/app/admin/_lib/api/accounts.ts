import type { ApiTransport } from "./http"
import type {
	AdminUserDetailsDto,
	AdminUserListItemDto,
	AdminUserListQuery,
	AdminUserPatchDto,
	DeactivateUsersRequestDto,
	DeactivateUsersResponseDto,
	LoginEntryDto,
} from "./types"

export const PAGE_SIZE_MIN = 1
export const PAGE_SIZE_MAX = 100
export const PAGE_SIZE_DEFAULT = 20

const isPageSize = (size: number) =>
	Number.isInteger(size) && size >= PAGE_SIZE_MIN && size <= PAGE_SIZE_MAX

/** Rejects paging values outside the contract (page >= 1, size 1..100). */
export function assertPaging(
	query: Pick<AdminUserListQuery, "page" | "size">,
): void {
	const { page, size } = query
	if (page !== undefined && (!Number.isInteger(page) || page < 1)) {
		throw new RangeError("page must be an integer >= 1")
	}
	if (size !== undefined && !isPageSize(size)) {
		throw new RangeError("size must be an integer in 1..100")
	}
}

/** Client of IAuthAPI (Module 3) — deck slide 10 `AccountsApiClient`. */
export interface AccountsApiClient {
	listUsers(
		query?: AdminUserListQuery,
		signal?: AbortSignal,
	): Promise<AdminUserListItemDto[]>
	getUser(userId: string, signal?: AbortSignal): Promise<AdminUserDetailsDto>
	getLoginHistory(
		userId: string,
		signal?: AbortSignal,
	): Promise<LoginEntryDto[]>
	updateUser(userId: string, changes: AdminUserPatchDto): Promise<void>
	deactivateUsers(
		userIds: DeactivateUsersRequestDto,
		signal?: AbortSignal,
	): Promise<DeactivateUsersResponseDto>
}

function userPath(userId: string): string {
	return `/admin/user/${encodeURIComponent(userId)}`
}

export function createAccountsApiClient(
	transport: ApiTransport,
): AccountsApiClient {
	return {
		listUsers(query = {}, signal) {
			assertPaging(query)
			return transport.json<AdminUserListItemDto[]>({
				method: "GET",
				path: "/admin/user",
				query: { ...query },
				signal,
			})
		},
		getUser(userId, signal) {
			return transport.json<AdminUserDetailsDto>({
				method: "GET",
				path: userPath(userId),
				signal,
			})
		},
		getLoginHistory(userId, signal) {
			return transport.json<LoginEntryDto[]>({
				method: "GET",
				path: `${userPath(userId)}/logins`,
				signal,
			})
		},
		updateUser(userId, changes) {
			return transport.empty({
				method: "PATCH",
				path: userPath(userId),
				body: changes,
			})
		},
		async deactivateUsers(userIds, signal) {
			const ids = await transport.json<unknown>({
				method: "DELETE",
				path: "/admin/user",
				body: userIds,
				signal,
			})
			if (
				!Array.isArray(ids) ||
				!ids.every(
					(id: unknown): id is number =>
						typeof id === "number" && Number.isFinite(id),
				)
			) {
				throw new TypeError("Invalid account deactivation response")
			}
			return ids
		},
	}
}
