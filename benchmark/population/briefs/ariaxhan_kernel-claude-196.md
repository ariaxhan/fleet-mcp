## State

A complete, independently verified feature has been sitting uncommitted in the working tree. Contract `CR-20260805235233-29894-26025`:

> Expose exact last-known Codex context occupancy on every UserPromptSubmit without reading or emitting conversation content

Five artifacts exist, none of them committed:

```
hooks/scripts/context-usage.py                                267 lines
tests/kernel9/test_context_usage.py                           420 lines
_meta/plans/context-usage-meter.md                             39
_meta/reports/context-usage-meter-implementation.md            91
_meta/reports/context-usage-meter-adversarial-verification.md 135
_meta/reviews/context-usage-meter-teardown.md                  50
```

The adversarial verification closes with **"No blocking findings"**, having independently reproduced the meter's numbers with a separate `awk`/`jq` pipeline (`total=58799, window=258400, percent=22.755…`, `exact=true`), confirmed read-only behavior by hashing every repo and `$HOME` file before and after, and measured the hook at `real 0.03s` emitting one 58-character line.

Work that ends uncommitted has shipped nothing, however green its tests are. This is that, exactly.

## Two real completion gaps

The feature is not merely uncommitted, it is unfinished in two specific ways that the repo's own gates catch:

**1. The generator binding was lost.** `HOOK_BINDINGS` in `scripts/generate-adapters.py` needs its `context-usage.py` UserPromptSubmit entry, or both generated adapters omit the hook. Without it `test_context_usage.py` fails three tests:

```
FAIL: test_adapter_generator_declares_the_meter_binding
FAIL: test_both_generated_host_hooks_bind_the_meter (hooks_file='hooks.json')
FAIL: test_both_generated_host_hooks_bind_the_meter (hooks_file='hooks/hooks.json')
```

**2. It is not registered in `hooks/gates.json`.** The violation corpus refuses:

```
DIVERGENCE: hooks/scripts/context-usage.py exists on disk but is absent from
hooks/gates.json. Every hook script is registered, or coverage silently skips it.
```

That registry is the authoritative list of every hook KERNEL ships, and it fails in both directions on purpose. It is doing its job here.

## Also recorded, separately actionable

The teardown found a packaging defect that is not this feature's fault and should not ride along in its fix:

> KERNEL 9.0.0's `tearitapart` skill requires `quality`, `testing`, and `security` skills plus a quality research file that are absent from the installed package.

## Done means

Both gaps closed, adapters regenerated, full suite green, merged to main.