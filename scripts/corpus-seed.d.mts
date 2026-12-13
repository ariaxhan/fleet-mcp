export interface SeedSource { repo: string; commit: string; path: string }
export interface PreparedSeed { entry: unknown; path: string; input: Record<string, any> }
export function prepareSeed(manifest: unknown, readSource: (source: SeedSource) => string | Buffer): PreparedSeed[];
export function publishSeed(entries: PreparedSeed[], origin: string, token: string, fetcher?: typeof fetch): Promise<{entry: unknown; result: any}[]>;
