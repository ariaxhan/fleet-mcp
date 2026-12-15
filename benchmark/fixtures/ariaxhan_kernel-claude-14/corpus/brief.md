## What should be built?

KERNEL researches anti-patterns before every implementation. Similar questions repeat across sessions, wasting tokens.

Add a semantic cache so repeated research queries return cached results instead of re-searching.

### Approach
- Before web search in the research step, check `_meta/cache/` for similar prior results
- If a cached result exists and is <7 days old (patterns) or <30 days (framework docs), return it
- Otherwise search and cache the result
- Cache format: markdown files in `_meta/cache/research/` with frontmatter (query, date, ttl)

## Files likely affected

- skills/build/SKILL.md (add cache check to research step)
- _meta/cache/research/ (new directory, cache files)
- commands/ingest.md (reference cache in research phase)

## Scope

Small (1-2 files)

## Done when

- [ ] Research step checks cache before searching
- [ ] Cache files created with TTL metadata
- [ ] Stale cache entries ignored (>TTL)
- [ ] No behavior change when cache is empty (cold start)

## Additional context

From simulation: Convergence contributor analysis. Semantic caching reduces API calls 70-80% for repeated domains. Start simple (file-based, exact match) — embeddings later.