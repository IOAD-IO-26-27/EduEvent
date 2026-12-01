/**
 * Boundary to the shared JWT session established by M2's `/login` (deck slide 10:
 * "Wspólna sesja JWT"). M1 never implements its own login and never stores tokens.
 *
 * Integration point: the shared-session owner registers how the current access
 * token is read via `registerSessionTokenProvider`. Until that happens, the
 * panel behaves as if there is no session and protected requests are not sent.
 */

type MaybeToken = string | null | undefined
export type SessionTokenProvider = () => MaybeToken | Promise<MaybeToken>

let tokenProvider: SessionTokenProvider = () => null

export function registerSessionTokenProvider(
	provider: SessionTokenProvider,
): void {
	tokenProvider = provider
}

export async function readSharedSessionToken(): Promise<string | null> {
	const token = await tokenProvider()
	return typeof token === "string" && token.trim() !== "" ? token : null
}

type Listener = () => void
const expiryListeners = new Set<Listener>()

/** Subscribe to `401 Unauthorized` responses observed during panel use. */
export function onSessionExpired(listener: Listener): () => void {
	expiryListeners.add(listener)
	return () => {
		expiryListeners.delete(listener)
	}
}

export function notifySessionExpired(): void {
	for (const listener of expiryListeners) listener()
}
