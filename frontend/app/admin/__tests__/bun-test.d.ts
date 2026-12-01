// Minimal typing of the `bun:test` subset used by M1 tests, so `tsc` passes
// without adding a dependency to the architect-owned package.json.
declare module "bun:test" {
	interface Matchers<R = void> {
		toBe(expected: unknown): R
		toEqual(expected: unknown): R
		toBeNull(): R
		toBeUndefined(): R
		toContain(expected: unknown): R
		toHaveLength(length: number): R
		toMatchObject(expected: object): R
		toThrow(expected?: unknown): R
		not: Matchers<R>
		rejects: Matchers<Promise<void>>
	}
	export function describe(name: string, fn: () => void): void
	export function test(name: string, fn: () => void | Promise<void>): void
	export function expect(actual: unknown): Matchers
}
