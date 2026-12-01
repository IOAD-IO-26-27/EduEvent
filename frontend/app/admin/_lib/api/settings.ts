import type { ApiTransport } from "./http"
import type { SystemSettingsDto, SystemSettingsPatchDto } from "./types"

/** Client of `/admin/settings` (backend owner pending) — deck slide 10 `SettingsApiClient`. */
export interface SettingsApiClient {
	getSettings(signal?: AbortSignal): Promise<SystemSettingsDto>
	updateSettings(settings: SystemSettingsPatchDto): Promise<void>
}

export function createSettingsApiClient(
	transport: ApiTransport,
): SettingsApiClient {
	return {
		getSettings(signal) {
			return transport.json<SystemSettingsDto>({
				method: "GET",
				path: "/admin/settings",
				signal,
			})
		},
		updateSettings(settings) {
			return transport.empty({
				method: "PATCH",
				path: "/admin/settings",
				body: settings,
			})
		},
	}
}
