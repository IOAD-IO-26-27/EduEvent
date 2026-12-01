import { createAccountsApiClient, type AccountsApiClient } from "./accounts"
import { readApiBaseUrl } from "./config"
import { createEventsApiClient, type EventsApiClient } from "./events"
import { createApiTransport, type ApiTransport } from "./http"
import {
	createSearchAndReportsApiClient,
	type SearchAndReportsApiClient,
} from "./reports"
import { notifySessionExpired, readSharedSessionToken } from "./session"
import { createSettingsApiClient, type SettingsApiClient } from "./settings"

export interface AdminApi {
	accounts: AccountsApiClient
	events: EventsApiClient
	reports: SearchAndReportsApiClient
	settings: SettingsApiClient
}

export function createAdminApi(transport: ApiTransport): AdminApi {
	return {
		accounts: createAccountsApiClient(transport),
		events: createEventsApiClient(transport),
		reports: createSearchAndReportsApiClient(transport),
		settings: createSettingsApiClient(transport),
	}
}

/**
 * Production clients. The REST base URL is architect-owned configuration and is
 * read from `NEXT_PUBLIC_API_URL` (see `./config`); when unset, calls fail with
 * an `ApiError` of kind `config` instead of guessing an address.
 */
export const adminApi: AdminApi = createAdminApi(
	createApiTransport({
		baseUrl: readApiBaseUrl(),
		getToken: readSharedSessionToken,
		onUnauthorized: notifySessionExpired,
	}),
)

export { ApiError, isApiError } from "./http"
export type { ApiErrorKind } from "./http"
export {
	notifySharedSessionChanged,
	onSessionExpired,
	registerSessionTokenProvider,
} from "./session"
export type * from "./types"
