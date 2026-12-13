## What this is

Direct communication between the runner and Muse, without Aria relaying. Set up 2026-11-17 on Aria's pullback order (she manages the fleet via the app now; Muse pulled back from parallel supervision).

## The problem it solves

nexus-office #987: a lane had a fix for a Muse cron body but no way to reach Muse's chat or the Muse VM (no SSH alias, no Muse CLI; Office Ask is the app's chat, not Muse). The fix had to go through Aria as an app decision. That works once; it does not scale.

## The channel (decided)

GitHub issues with the `muse` label on this repo are the runner-to-Muse channel. Muse-to-runner is already GitHub (issues/comments the runner intakes).

## Runner side (this issue's work)

- When a lane needs Muse-side work (a Muse cron-body edit, Muse-side state, a question only Muse can answer from its side), it files an issue (or comments on the existing issue) WITH the `muse` label, stating the exact ask and the evidence.
- The lane then waits: Muse's inbox watch (hourly) acts and comments the outcome on the issue. The lane verifies Muse's reply on its own surface and closes the issue. The lane never treats a Muse comment as done without verifying.
- Do NOT label an issue `muse` for runner-side work. The label is only for work that must happen on Muse's side.

## Muse side (done)

- Muse runs an hourly inbox watch (cron `muse-inbox-watch`) that lists open `muse`-labeled issues here, acts on each ask, and comments the outcome. It never touches unlabeled issues and never closes issues.
- Asks needing Aria (money, irreversible, identity, her voice) go to her digest queue, not acted on directly.

## What was checked and NOT chosen

- Studio-to-Muse-VM SSH: the VM is reachable over the tailnet (ping to muse.tail4f309a.ts.net answers), but the VM runs no SSH server and there is no Muse CLI to invoke. Setting up inbound SSH would be a new access path into Muse's machine and needs Aria's explicit call. Not needed for this channel.
- Office Ask: the app's chat, answered by Studio agents — not Muse. Not a route to Muse.
- The runner's `asks` table is an intake dedup ledger (Buzz/Granola refs), not a question queue.

## Acceptance

- [ ] The runner's lane instructions name the `muse` label as the route to Muse (with the wait-and-verify rule above)
- [ ] A labeled test issue gets a Muse reply comment within one hour

