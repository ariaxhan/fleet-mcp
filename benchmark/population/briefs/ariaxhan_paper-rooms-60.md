## Defect — P0 hotfix (reported by Aria, 2026-10-29 20:03 PT)

Live App Store app (1.3 build 8) on Aria's iPhone: after bringing an arXiv paper to the Desk, the FLOORS directory shows "Your building is empty" and the banner **"COULD NOT KEEP THIS ON DEVICE"** is shown. The paper was not persisted on device — no floor, no room, nothing shelved.

Paper: arXiv 2610.37624 — "Rare, Relevant, and Still Wrong: How Memory Fails LLM Group Decisions" (cs.AI, published 2026-10-27). DataCite record 10.48550/arXiv.2610.37624 verified live and normal.

## Evidence chain (verified from source, main @ 9c00c74)

- The banner text exists exactly once: `src/state/runtime.ts` — `storageFailed()` fires the toast; `keep(op)` attaches it as the rejection handler for every IndexedDB write (`op.catch(storageFailed)`). The actual rejection error is discarded — the failure is currently undiagnosable from the app itself.
- Shelve path: `src/state/desk-actions.ts` `persistShelved()` → `keep(db.put('papers', …))`, `keep(db.put('decisions', …))`, `keep(db.put('saved', …))`.
- Boot path: `src/state/store.ts` `boot()` → `readAll()` failure also calls `storageFailed()` and leaves the building empty — matches the screenshot exactly (empty FLOORS + banner).
- Storage layer: `src/storage/db.ts` — IndexedDB `paper-rooms` v5, stores papers/saved/highlights/notes/collections/decisions/map. `openOnce()` rejects after a 2000 ms timeout; `tx()` settles only on the single request's success/error, not transaction completion/abort.

## Acceptance

- [ ] Failure reproduced with the real paper record (real ingest pipeline output), with the actual rejection error captured (name + message), not inferred.
- [ ] Root cause fixed at the source in `src/storage/db.ts` / callers — no workaround, no retry-around.
- [ ] Regression test that fails before the fix and passes after (repo test patterns; storage upgrades keep an old-version fixture + preservation assertion per project rules).
- [ ] `npm test` + `npm run build` green; GitHub CI WebKit lanes green (WebKit is the shipped-engine authority).
- [ ] Native surface: iOS Simulator build/install/launch of the fixed build; a paper brought to the desk persists, shows a floor and a room, and survives a relaunch.
- [ ] Fix landed on `main` and pushed through the release path (version/build bump + release script) as far as it goes without Aria; any remaining Aria-only step named exactly.
