# Interrupt pre-implementation review

Tier 2. PROCEED with caveats: telemetry is lossy and host live-fire verification
must remain explicitly pending. Input validation, bounded record size, jq JSON
escaping, no executable payload content, silent failure, and bounded replay address
the relevant Big 5 and security concerns. Existing secret gates are unchanged.
Tests cover registration, capture, resume, malformed input, system exclusion and
missing dependency. Generated invariant edits come from governance/kernel.md.tmpl.
