import { createAccountsApiClient } from "./api/accounts"
import { readApiBaseUrl } from "./api/config"
import {
	createApiTransport,
	isApiError,
	type ApiTransportConfig,
} from "./api/http"
import { readSharedSessionToken } from "./api/session"

export type AccessResult = "no_session" | "granted" | "denied" | "error"

export async function checkAdminAccess(
	signal: AbortSignal,
	config: Pick<ApiTransportConfig, "baseUrl" | "getToken" | "fetchImpl"> = {
		baseUrl: readApiBaseUrl(),
		getToken: readSharedSessionToken,
	},
): Promise<AccessResult> {
	try {
		const token = await config.getToken()
		signal.throwIfAborted()
		if (!token?.trim()) return "no_session"

		// The initial probe interprets 401 as denial. Operational clients
		// publish session expiry after the guard has granted access.
		const accounts = createAccountsApiClient(
			createApiTransport({
				baseUrl: config.baseUrl,
				fetchImpl: config.fetchImpl,
				getToken: () => token,
			}),
		)
		const users = await accounts.listUsers({ page: 1, size: 1 }, signal)
		signal.throwIfAborted()
		return Array.isArray(users) ? "granted" : "error"
	} catch (error) {
		signal.throwIfAborted()
		if (
			isApiError(error) &&
			(error.kind === "unauthorized" || error.kind === "forbidden")
		) {
			return "denied"
		}
		return "error"
	}
}
