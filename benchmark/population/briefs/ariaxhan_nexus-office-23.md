🔧 **Ready to build** after M2

**In one line:** four named bots with their own thread, memory and last line, so the roster reads like a team and a raised hand says who is asking.

| | |
|---|---|
| The bots | Chief, Inbox, Release, Research (decided 2026-08-26) |
| A bot is | a name, identity prose, a commission family, a memory shard, a model pin, in `_meta/bots.json` |
| What changes in the harness | a session per bot; one gate file per bot so two asks never clobber; `/api/chat` takes `bot` |
| Usable when | two bots show distinct last lines and a gate names its bot |
| Effort | about 12 agent hours |

```mermaid
flowchart LR
  B[(bots.json)] --> H[harness<br/>session per bot]
  H --> G1[gate · Chief] & G2[gate · Release]
  H --> S[office serve<br/>/api/bots]
  S --> R[roster<br/>bots above repos]
  R --> C[thread per bot]
```

**Build**
- [ ] `_meta/bots.json` with the four bots
- [ ] Harness: per-bot session and gate file `pending-question.<bot>.json`; the answer path takes bot and id
- [ ] `office serve`: `/api/bots` with status and last line; the gate record carries `bot`
- [ ] App: bots section, thread per bot, "who is asking" on the gate sheet. Polling stays; streaming is not a milestone
- [ ] Attach photos to a bot message: the app (and later the phone page) sends an image with the text; `office serve` stores it under `_meta/logs/bots/<id>/` and the harness hands the path to `claude -p` or `codex exec -i` (both CLIs take image files; verify the flag before building). Asked 2026-08-26.
- [ ] Each bot's `purpose` line shows where the bot does (done in M1, see the budget issue)
- [ ] `flow` retires into the app: its sources (jobs registry, granola, intake, pipeline heartbeat) become `client/sources/*.py`

**Check**
- [ ] two bots raise gates at once; both show, both answer independently, neither is lost
- [ ] `flow --json` and `/api/world.sections` agree on every number, then `flow` is deleted

<details><summary>Proof</summary>

One global gate file today: `permissions.py:113-119`. No agent identity in the harness: `dashboard/server.py:78` keeps `live_jobs` as one dict. `flow` sources: `_meta/services/flow` lines 101 to 207.
</details>

