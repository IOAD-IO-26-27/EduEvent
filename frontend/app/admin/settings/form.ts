import type { SystemSettingsDto, SystemSettingsPatchDto } from "../_lib/api"

export const numericFields = [
	["defaultSeatingLimit", "Domyślny limit miejsc"],
	["maxLoginAttempts", "Maksymalna liczba prób logowania"],
] as const

export function readSettingsPatch(
	fields: FormData,
	current: SystemSettingsDto,
): SystemSettingsPatchDto {
	const patch: SystemSettingsPatchDto = {}
	const registration = fields.get("registrationEnabled")
	if (registration === "true" || registration === "false") {
		const enabled = registration === "true"
		if (enabled !== current.registrationEnabled) {
			patch.registrationEnabled = enabled
		}
	} else if (registration !== "" || current.registrationEnabled !== undefined) {
		throw new RangeError("Wybierz stan rejestracji nowych kont.")
	}

	for (const [key, label] of numericFields) {
		const raw = fields.get(key)
		if (raw === "" && current[key] === undefined) continue
		const value = typeof raw === "string" && raw.trim() ? Number(raw) : NaN
		if (!Number.isFinite(value)) {
			throw new RangeError(`${label} — podaj poprawną liczbę.`)
		}
		if (value !== current[key]) patch[key] = value
	}
	return patch
}
