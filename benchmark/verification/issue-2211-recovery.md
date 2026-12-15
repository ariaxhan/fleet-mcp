# Dependency evidence recovery, 2026-12-15 UTC

nexus-office#2211 found a circular wait: #58 needs #59's source recovery, while #59 waited for #58's missing prerequisite files. No eligibility gate was removed.

The exact original history survives in canonical fleet-mcp at refs/runner/wip/2546. Recovered commits a8cac70 and 4449221dfce08ed36045932c0bfcf4c55228cd50 by local Git fetch and fast-forward into the private sibling checkout. No historical receipt was rewritten. The trusted runner receives an intermediate .nexus-prepared.json request, so an incomplete parent acceptance cannot discard these prerequisites again.

Updated #59's brief with the immutable recovery ref and an explicit release of its wait on #58. Independently checked runner_sdk.loop.disclaimed and hold_wake: the disclaimer releases that named dependency even while #58 remains OPEN. #59 still owns all original acceptance, including independent review. #58 remains incomplete until #59 completes.

Checks run on the recovered tree this attempt:

- `npm test`: passed, 195 TypeScript tests plus migrations and archive tests (7 archive tests). Log: /tmp/nexus-2211-fleet-tests.log.
- `python3.12 -m unittest discover -s benchmark/tasks -p 'test_*.py'`: passed, 3 tests. Log: /tmp/nexus-2211-preflight-tests.log.
- `python3.12 -m unittest discover -s tests -p 'bench_*test.py'`: passed, 24 tests using synthetic harness agents. Log: /tmp/nexus-2211-benchmark-tests.log.
- `python3.12 benchmark/tasks/preflight.py --source-root /Users/slowember/Developer/Vaults/CodingVault --output /tmp/nexus-2211-source-recovery.json`: expected exit 1, not-ready, 1 of 60 ready. This is an honest incomplete-input result, not acceptance.
- nexus-office `python3.12 -m unittest discover -s runner/tests`: passed, 606 tests, 6 skipped.

No real benchmark agent arm, pilot, or freeze ran. No runner code changed or service restarted. No UI changed. Local shadow ineligible: this is exact historical evidence recovery and dependency routing, without an existing isolated failing credential-free implementation test. Fleet recall returned freshness_unmet; permitted agentdb fallback returned No DB. The requested runner/workspace.py moved to runner-sdk/runner_sdk/workspace.py and was read there. The whats-actually-running skill's scripts/whats-running.sh is absent from this checkout; source identities were verified directly with Git rather than inferring live deployment.
