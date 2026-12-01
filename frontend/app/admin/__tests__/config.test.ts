import { describe, expect, test } from "bun:test"
import { existsSync, readFileSync } from "node:fs"
import { fileURLToPath } from "node:url"
import { API_BASE_URL_ENV, readApiBaseUrl } from "../_lib/api/config"

function repoFile(relative: string): string {
	return fileURLToPath(new URL(`../../../../${relative}`, import.meta.url))
}

describe("API base URL configuration", () => {
	test("uses the variable provided by the official scaffold", () => {
		expect(API_BASE_URL_ENV).toBe("NEXT_PUBLIC_API_URL")
	})

	test("reads the configured value at call time", () => {
		const previous = process.env.NEXT_PUBLIC_API_URL
		try {
			process.env.NEXT_PUBLIC_API_URL = "http://api.example.test"
			expect(readApiBaseUrl()).toBe("http://api.example.test")
			delete process.env.NEXT_PUBLIC_API_URL
			expect(readApiBaseUrl()).toBeUndefined()
		} finally {
			if (previous === undefined) delete process.env.NEXT_PUBLIC_API_URL
			else process.env.NEXT_PUBLIC_API_URL = previous
		}
	})

	test("matches .env.example and both Compose files when present", () => {
		// Root scaffold files may be outside the test context (for example in
		// the frontend container); only those that exist are checked.
		for (const file of [
			".env.example",
			"docker-compose.yaml",
			"docker-compose.dev.yaml",
		]) {
			const path = repoFile(file)
			if (!existsSync(path)) continue
			expect(readFileSync(path, "utf8")).toContain(`${API_BASE_URL_ENV}=`)
		}
	})
})
