/**
 * Wire DTOs for the endpoints used by M1, transcribed from openapi.yml
 * (JSON, camelCase, timestamps as numbers). Optional markers follow the
 * `required` lists of the contract exactly.
 */

// ---- IAuthAPI (Module 3): /admin/user* ----

/** `UserSchema` component. */
export interface UserDto {
	id: number
	email: string
	username: string
	name?: string
	surname?: string
	profileUrl?: string
	description?: string
	createTimestamp?: number
	lastUpdateTimestamp?: number
}

/** Item of the array returned by `GET /admin/user`. */
export interface AdminUserListItemDto {
	userId: number
	email?: string
	allowLogin?: boolean
	username: string
	name?: string
	surname?: string
	profileUrl?: string
	description?: string
	createTimestamp: number
	deactivateTimestamp?: number
	lastUpdateTimestamp: number
}

/** Query parameters of `GET /admin/user` (server-side paging and filters). */
export interface AdminUserListQuery {
	/** integer >= 1, default 1 */
	page?: number
	/** integer 1..100, default 20 */
	size?: number
	startCreateDate?: number
	endCreateDate?: number
	startDeactivationDate?: number
	endDeactivationDate?: number
	startLastActivityDate?: number
	endLastActivityDate?: number
	loginDisabled?: boolean
	username?: string
	name?: string
	surname?: string
	permissions?: string[]
}

/** `GET /admin/user/{id}` 200 body. The contract marks no field as required. */
export interface AdminUserDetailsDto {
	user?: UserDto
	allowLogin?: boolean
	permissions?: string[]
	groups?: number[]
}

/** `PATCH /admin/user/{id}` request body. */
export interface AdminUserPatchDto {
	allowLogin?: boolean
	email?: string
	username?: string
	name?: string
	surname?: string
	permissions?: string[]
}

/** Item of `GET /admin/user/{id}/logins`. */
export interface LoginEntryDto {
	method?: string
	timestamp?: number
	success?: boolean
}

/**
 * `DELETE /admin/user` request and response are `string[]`, while list IDs
 * are numbers. The conversion is the open question M1-USER-ID; these types
 * intentionally stay wire-exact and no conversion is provided here.
 */
export type DeactivateUsersRequestDto = string[]
export type DeactivateUsersResponseDto = string[]

// ---- IEventsAPI (Module 4): /event/categories ----

export type CategoryNamesDto = string[]

// ---- ISearchReportsAPI (Module 6): /admin/reports* ----

export interface SystemReportDto {
	totalUsers: number
	activeUsers?: number
	totalEvents: number
	publishedEvents?: number
	totalRegistrations: number
	totalAttendances: number
}

export interface SystemReportQuery {
	startDate?: number
	endDate?: number
}

export type ReportExportFormat = "csv" | "pdf"

export interface ReportFile {
	blob: Blob
	filename: string
	contentType: string
}

// ---- System settings: /admin/settings (backend owner pending) ----

export interface SystemSettingsDto {
	registrationEnabled?: boolean
	defaultSeatingLimit?: number
	maxLoginAttempts?: number
}

export type SystemSettingsPatchDto = SystemSettingsDto

// ---- Frontend view model (deck slide 11) ----

/**
 * Local account view combined from `GET /admin/user` and `GET /admin/user/{id}`
 * (not a raw server response). `allowLogin === false` means login is blocked.
 */
export interface UserAccount {
	id: number
	username: string
	email?: string
	name?: string
	surname?: string
	createTimestamp?: number
	deactivateTimestamp?: number
	allowLogin?: boolean
	permissions?: string[]
}
