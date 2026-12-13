Recurrence of the Oct 29-30 wedge (prior issue #756, closed after the Oct 30 clear).

Defect: com.aria.ollama-serve liveness wedged rc1 for 4 consecutive 15-min cycles on 2026-11-19: 14:45:11Z, 15:00:11Z, 15:15:11Z, 15:30:11Z. Each: 'liveness-http: http://127.0.0.1:11434/api/tags did not answer within 10s (curl rc=28)'.

Independent verification this run (2026-11-19 ~15:42Z, from the VM via studio-ssh): direct curl to /api/tags timed out at 20s (HTTP 000, partial body only); /api/ps answers HTTP 200 immediately; `ollama serve` process alive (PID 11109, since Nov 6); launchd job com.aria.ollama-serve loaded (PID 10896). So the server is up but /api/tags is not completing - same signature as #756.

Owner: Nexus Office chat - substrate fix lane (runner / brief store / liveness).

Completion surface: liveness shows com.aria.ollama-serve healthy (rc0) in a fresh cycle with /api/tags answering within 10s.

Stall: no fix dispatched by the next supervision sweep - the sweep verifies this issue on its surface and acts in the run that finds it stalled.

## Acceptance
- [ ] Liveness shows com.aria.ollama-serve healthy (rc 0) in a fresh cycle
- [ ] /api/tags answers within 10s

