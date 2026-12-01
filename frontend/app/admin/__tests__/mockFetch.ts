// Test-only fetch double. Never imported by production code.

export interface RecordedCall {
	url: string
	method: string
	headers: Headers
	body: unknown
}

export interface MockFetch {
	fetch: typeof fetch
	calls: RecordedCall[]
}

export function mockFetch(
	respond: (call: RecordedCall) => Response | Promise<Response>,
): MockFetch {
	const calls: RecordedCall[] = []
	const impl = async (
		input: RequestInfo | URL,
		init?: RequestInit,
	): Promise<Response> => {
		const raw = init?.body
		const call: RecordedCall = {
			url: String(input),
			method: init?.method ?? "GET",
			headers: new Headers(init?.headers),
			body: typeof raw === "string" ? JSON.parse(raw) : undefined,
		}
		calls.push(call)
		return respond(call)
	}
	return { fetch: impl as unknown as typeof fetch, calls }
}

export function jsonResponse(data: unknown, status = 200): Response {
	return new Response(JSON.stringify(data), {
		status,
		headers: { "Content-Type": "application/json" },
	})
}
