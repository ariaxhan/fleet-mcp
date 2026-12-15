Aria's commission (2026-10-17, via main): "bundle it all together, its one single thing. input -> coordinator work -> publication end to end. all we do is define inputs. should be a unified system."

## The system
ONE input layer for the fleet. Every input class enters the SAME path:
input → Tower/coordinator work → publication, end to end. Deterministic — no LLM anywhere in the trigger path. Humans only define inputs: a config naming repos × input classes. Polling (fleet pattern: per-repo since-watermarks, ETag conditionals, rate-limit backoff, ~5 min cadence — never every minute).

## Input classes (all five, one path)
1. Issue comments
2. Issue creation
3. PR comments
4. PR review comments
5. Failed check runs

The installed com.nexus.issue-comment-watch covers only classes 1–2 (and excludes PR comments in code; failed checks were left to a different watcher) — it is the narrow predecessor this system replaces. On proof of the unified job, the old job row is retired.

## Folded in: the stale-metadata defect (was #403)
The old watcher decides tracked-ness from the ISSUE's labels/body, read through a 1-hour metadata cache, and advances its watermark past skipped comments — a comment on a newly-tracked issue can be lost permanently. The unified layer decides tracked-ness from the input CONFIG plus fresh reads at poll time; no cached-metadata gating, no silent skips: an input that matches the config always produces a work item; one that does not is logged as a counted skip with its reason.

## Completion surface
Live proof, one per class: a fresh test input of each of the five classes produces exactly one Tower work item (dedupe keyed per input), receipts posted here. Then the predecessor job row is retired and this issue closes, with #403 closed as folded-in.

Owner: Nexus Office chat. Stall window: 24h.