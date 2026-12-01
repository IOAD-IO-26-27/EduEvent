/**
 * Name of the architect-owned variable that carries the REST base URL. It is
 * declared in `.env.example` and passed to the frontend container by both
 * `docker-compose.yaml` and `docker-compose.dev.yaml`.
 */
export const API_BASE_URL_ENV = "NEXT_PUBLIC_API_URL"

/**
 * Reads the REST base URL. The property access must stay literal so Next.js
 * can inline the `NEXT_PUBLIC_` value into the browser bundle.
 */
export function readApiBaseUrl(): string | undefined {
	return process.env.NEXT_PUBLIC_API_URL
}
