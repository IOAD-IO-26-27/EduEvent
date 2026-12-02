import type { SessionTokenProvider } from "./session"

export type ApiErrorKind =
	| "config" // API base URL not configured
	| "no_session" // no shared JWT available; request not sent
	| "network" // request failed before an HTTP response
	| "unauthorized" // 401
	| "forbidden" // 403
	| "not_found" // 404
	| "http" // any other non-2xx

export class ApiError extends Error {
	readonly kind: ApiErrorKind
	readonly status: number | null

	constructor(
		kind: ApiErrorKind,
		message: string,
		status: number | null = null,
	) {
		super(message)
		this.name = "ApiError"
		this.kind = kind
		this.status = status
	}
}

export function isApiError(value: unknown): value is ApiError {
	return value instanceof ApiError
}

export type QueryValue =
	| string
	| number
	| boolean
	| readonly (string | number | boolean)[]
	| null
	| undefined
export type Query = Record<string, QueryValue>

export type HttpMethod = "GET" | "PUT" | "PATCH" | "DELETE" | "POST"

/**
 * Every endpoint used by M1 is covered by the root-level
 * `bearerHttpAuthentication` requirement of openapi.yml (no operation
 * overrides it), so the transport has no unauthenticated mode: the
 * `Authorization: Bearer <JWT>` header is always attached and a request is
 * never sent without a shared session token.
 */
export interface RequestOptions {
	method: HttpMethod
	path: string
	query?: Query
	body?: unknown
	accept?: string
	signal?: AbortSignal
}

export interface BinaryResponse {
	blob: Blob
	contentType: string
	contentDisposition: string | null
}

export interface ApiTransport {
	json<T>(options: RequestOptions): Promise<T>
	/**
	 * Like `json`, but a successful response without a body (HTTP 204 or zero
	 * bytes) resolves to `null` instead of failing. Any non-empty body that is
	 * not valid JSON still rejects.
	 */
	optionalJson<T>(options: RequestOptions): Promise<T | null>
	empty(options: RequestOptions): Promise<void>
	binary(options: RequestOptions): Promise<BinaryResponse>
}

export interface ApiTransportConfig {
	baseUrl: string | undefined
	getToken: SessionTokenProvider
	fetchImpl?: typeof fetch
	onUnauthorized?: () => void
}

/** Serializes query using OpenAPI defaults (form style, exploded arrays). */
export function buildUrl(baseUrl: string, path: string, query?: Query): string {
	const base = baseUrl.replace(/\/+$/, "")
	const params = new URLSearchParams()
	for (const [key, value] of Object.entries(query ?? {})) {
		if (value === undefined || value === null) continue
		if (Array.isArray(value)) {
			for (const item of value) params.append(key, String(item))
		} else {
			params.append(key, String(value))
		}
	}
	const qs = params.toString()
	return `${base}${path}${qs ? `?${qs}` : ""}`
}

const STATUS_ERRORS: Partial<Record<number, [ApiErrorKind, string]>> = {
	401: ["unauthorized", "Sesja wygasła lub jest nieprawidłowa."],
	403: ["forbidden", "Brak uprawnień do tej operacji."],
	404: ["not_found", "Nie znaleziono zasobu."],
}

function errorFor(status: number): ApiError {
	const known = STATUS_ERRORS[status]
	if (known) return new ApiError(known[0], known[1], status)
	return new ApiError("http", `Serwer zwrócił błąd (HTTP ${status}).`, status)
}

function normalizeToken(raw: string | null | undefined): string | null {
	return typeof raw === "string" && raw.trim() !== "" ? raw : null
}

export function createApiTransport(config: ApiTransportConfig): ApiTransport {
	const send = async (options: RequestOptions): Promise<Response> => {
		const baseUrl = config.baseUrl?.trim()
		if (!baseUrl) {
			throw new ApiError("config", "Adres API nie został skonfigurowany.")
		}

		const token = normalizeToken(await config.getToken())
		options.signal?.throwIfAborted()
		if (!token) throw new ApiError("no_session", "Brak aktywnej sesji.")

		const headers = new Headers({ Authorization: `Bearer ${token}` })
		if (options.accept) headers.set("Accept", options.accept)

		let body: string | undefined
		if (options.body !== undefined) {
			headers.set("Content-Type", "application/json")
			body = JSON.stringify(options.body)
		}

		const url = buildUrl(baseUrl, options.path, options.query)
		const doFetch = config.fetchImpl ?? fetch
		let response: Response
		try {
			response = await doFetch(url, {
				method: options.method,
				headers,
				body,
				signal: options.signal,
				cache: "no-store",
			})
		} catch (cause) {
			if (cause instanceof DOMException && cause.name === "AbortError") {
				throw cause
			}
			throw new ApiError("network", "Nie udało się połączyć z serwerem.")
		}

		options.signal?.throwIfAborted()
		if (!response.ok) {
			if (response.status === 401) config.onUnauthorized?.()
			throw errorFor(response.status)
		}
		return response
	}

	return {
		async json<T>(options: RequestOptions): Promise<T> {
			const response = await send({ accept: "application/json", ...options })
			return (await response.json()) as T
		},
		async optionalJson<T>(options: RequestOptions): Promise<T | null> {
			const response = await send({ accept: "application/json", ...options })
			if (response.status === 204) return null
			const bytes = await response.arrayBuffer()
			// Check before UTF-8 decoding, which strips a leading BOM.
			if (bytes.byteLength === 0) return null
			return JSON.parse(new TextDecoder().decode(bytes)) as T
		},
		async empty(options: RequestOptions): Promise<void> {
			await send(options)
		},
		async binary(options: RequestOptions): Promise<BinaryResponse> {
			const response = await send(options)
			return {
				blob: await response.blob(),
				contentType: response.headers.get("Content-Type") ?? "",
				contentDisposition: response.headers.get("Content-Disposition"),
			}
		},
	}
}
