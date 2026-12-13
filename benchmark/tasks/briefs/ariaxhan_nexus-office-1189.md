Defect: com.aria.mlx-serve is wedged: the MLX model server on 127.0.0.1:8791 (mlx-community/Qwen3-Coder-30B-A3B-Instruct-4bit) accepts connections but no longer completes requests.

Evidence:
- Liveness: rc0 alive through 2026-11-20T03:30:21Z (1-token request in 2.3s), then rc1 wedged at 03:45:21Z, 04:00:21Z, 04:15:21Z, 04:30:21Z, each cycle: "liveness-openai: http://127.0.0.1:8791 did not complete a 1-token request within 400s (timed out): serving the port is not serving the model".
- Independent direct check by the nexus-health-watch (2026-11-20T04:42Z): curl /v1/models timed out within 8s (empty response); POST /v1/chat/completions timed out within 25s (empty response). The port answers nothing promptly.
- Escalation of the prior run's probe-3 suspicion (03:42-03:46Z): three consecutive direct POST /v1/chat/completions timed out (25s, 60s, 15s) while /v1/models still answered 200, completions were stalling then; the server is now fully wedged.
- Context (not asserted as cause): a Studio-wide codex stall is in progress and 4 runner attempts in the last 24h failed with "timed out after 14400s"; a lane may be holding the model with a long generation.

Owner: Nexus Office chat: substrate fix lane (runner / brief store / liveness).

Completion surface: liveness shows com.aria.mlx-serve rc0 alive in a fresh cycle (1-token request completes promptly), corroborated by a direct /v1/chat/completions round-trip.

Stall: no fix dispatched by the next supervision sweep: the sweep verifies this issue on its surface and acts in the run that finds it stalled.

## Acceptance
- [ ] Liveness shows com.aria.mlx-serve rc0 alive in a fresh cycle (1-token request completes promptly)
- [ ] A direct /v1/chat/completions round-trip completes promptly

