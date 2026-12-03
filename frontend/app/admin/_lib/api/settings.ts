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
		async getSettings(signal) {
			const body = await transport.json<unknown>({
				method: "GET",
				path: "/admin/settings",
				signal,
			})
			if (typeof body !== "object" || body === null || Array.isArray(body)) {
				throw new TypeError("Nieprawidłowa odpowiedź API ustawień.")
			}
			const settings = body as Record<string, unknown>
			if (
				("registrationEnabled" in settings &&
					typeof settings.registrationEnabled !== "boolean") ||
				("defaultSeatingLimit" in settings &&
					!Number.isFinite(settings.defaultSeatingLimit)) ||
				("maxLoginAttempts" in settings &&
					!Number.isFinite(settings.maxLoginAttempts))
			) {
				throw new TypeError("Nieprawidłowa odpowiedź API ustawień.")
			}
			return settings as SystemSettingsDto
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
