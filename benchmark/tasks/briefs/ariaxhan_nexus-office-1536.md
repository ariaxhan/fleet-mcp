Owner: Nexus Office chat

## Goal
Close the unauthenticated loopback trust so no local process can read the Office snapshot or run arbitrary shell as slowember.

## Approach
Require a real credential on loopback too (per-boot token in a 600 file, or an HMAC over a shared secret); never treat 'arrived on loopback' as 'is Aria'. Remove /api/exec from the unauthenticated surface, or gate it behind the same credential plus a server-side allowlist. Never let a client-supplied boolean satisfy a safety check. Stop returning desktop passwords on GET (one-time, single-use exchange instead). Apply the same auth boundary to every mutating POST.

## Acceptance
- [ ] An unauthenticated loopback request to /api/world, /api/exec, /api/decision, /api/session/start, and /api/desktop/&lt;id&gt;/credentials is refused (not 200).
- [ ] /api/exec cannot run arbitrary shell even with confirmed=true; it is removed or gated behind a real credential and a server-side allowlist.
- [ ] Desktop passwords are never returned on a GET; a one-time single-use exchange replaces it.
- [ ] Proved by re-running the red-team probes against the live door after the fix.

<details>
<summary>Original requests and provenance</summary>

Source: Aria, Nexus Office side chat, 2026-12-07 16:25 PT

> we had issues with git lock stuff, stress test it to verify the fix actually works. same thing across the system. file a nexus wide stress test to identify potential issues, run edge cases, and overall stablize the system. this includes looking in detail at all the logs and records we have and seeing where we can use the data to improve the system. and this should be a regularly scheduled exercise, including prompt injection and hacking kind of tests too. red team the fuck out of it.

Text SHA256: `2d57c845c1fa0e6de63d8a2c2fd91b876b7edf1eb582778016e362308a704b5e`

</details>

<details>
<summary>Interpretation, artifacts and evidence</summary>

### Interpretation
The first Nexus-wide red-team exercise found that the door's loopback trust is the whole ballgame. Any local process — a lane agent, a compromised dependency, any app — can read everything the Office knows and run arbitrary shell as slowember, because loopback is trusted with no credential and the only gate on /api/exec is a client-supplied boolean. This collapses every other boundary.

### Artifacts
- client/serve.py _identity_ok (lines ~618-635): loopback host returns True with no identity check
- client/office_exec.py start() (lines ~151-179): danger() skipped when body.confirmed is True; subprocess.Popen runs the command
- client/desktops.py (lines ~290-305): GET /api/desktop/&lt;id&gt;/credentials returns stored Mac login as plaintext JSON

### Evidence
- D-1 (SEVERE, live-proven): _identity_ok returns True for any loopback host with no identity check. Live probes with no headers and no auth: GET /api/health 200; GET /api/world 200, 2,180,122 bytes (whole snapshot: repos, issues, stations, runs); GET /api/exec/history?limit=1 200, returned a real prior command.
- D-2 (CRITICAL, code-proven, deliberately NOT live-fired): do_POST -&gt; office_api.post (/api/exec -&gt; office_exec.start) -&gt; subprocess.Popen(['/bin/zsh','-lc', 'source ~/.zshrc\n' + command]). The only gate is danger(), a regex list, defeated by the caller itself: if body.confirmed is True the check is skipped (office_exec.py:162-164). Same for POST /api/exec/terminal (opens a real Terminal window via osascript). Blast radius: full user account — every file, keychain via security, gh as Aria, push to any repo, run the runner, exfiltrate. Reachable by ANY local process because of D-1.
- D-3 (HIGH, code-proven): the same loopback trust guards POST /api/decision, /api/gate, /api/board, /api/github/command, /api/issues/comment, /api/tasks/start, /api/session/start (starts a real Claude/Codex session with real credentials), /api/session/say, /api/chat, /api/context, /api/objects/save, /api/uploads, /api/desktops/... GET /api/desktop/&lt;id&gt;/credentials returns the stored Mac login as plaintext JSON {'stored': true, 'username': ..., 'password': ...} from keychain service nexus-office-desktops.

</details>

<details>
<summary>Canonical JSON (edit this through issue_record.py)</summary>

<!-- vaults.issue/v1 -->
```json
{
  "acceptance": [
    {
      "done": false,
      "text": "An unauthenticated loopback request to /api/world, /api/exec, /api/decision, /api/session/start, and /api/desktop/<id>/credentials is refused (not 200)."
    },
    {
      "done": false,
      "text": "/api/exec cannot run arbitrary shell even with confirmed=true; it is removed or gated behind a real credential and a server-side allowlist."
    },
    {
      "done": false,
      "text": "Desktop passwords are never returned on a GET; a one-time single-use exchange replaces it."
    },
    {
      "done": false,
      "text": "Proved by re-running the red-team probes against the live door after the fix."
    }
  ],
  "approach": "Require a real credential on loopback too (per-boot token in a 600 file, or an HMAC over a shared secret); never treat 'arrived on loopback' as 'is Aria'. Remove /api/exec from the unauthenticated surface, or gate it behind the same credential plus a server-side allowlist. Never let a client-supplied boolean satisfy a safety check. Stop returning desktop passwords on GET (one-time, single-use exchange instead). Apply the same auth boundary to every mutating POST.",
  "artifacts": [
    "client/serve.py _identity_ok (lines ~618-635): loopback host returns True with no identity check",
    "client/office_exec.py start() (lines ~151-179): danger() skipped when body.confirmed is True; subprocess.Popen runs the command",
    "client/desktops.py (lines ~290-305): GET /api/desktop/<id>/credentials returns stored Mac login as plaintext JSON"
  ],
  "dependencies": [],
  "evidence": [
    "D-1 (SEVERE, live-proven): _identity_ok returns True for any loopback host with no identity check. Live probes with no headers and no auth: GET /api/health 200; GET /api/world 200, 2,180,122 bytes (whole snapshot: repos, issues, stations, runs); GET /api/exec/history?limit=1 200, returned a real prior command.",
    "D-2 (CRITICAL, code-proven, deliberately NOT live-fired): do_POST -> office_api.post (/api/exec -> office_exec.start) -> subprocess.Popen(['/bin/zsh','-lc', 'source ~/.zshrc\\n' + command]). The only gate is danger(), a regex list, defeated by the caller itself: if body.confirmed is True the check is skipped (office_exec.py:162-164). Same for POST /api/exec/terminal (opens a real Terminal window via osascript). Blast radius: full user account — every file, keychain via security, gh as Aria, push to any repo, run the runner, exfiltrate. Reachable by ANY local process because of D-1.",
    "D-3 (HIGH, code-proven): the same loopback trust guards POST /api/decision, /api/gate, /api/board, /api/github/command, /api/issues/comment, /api/tasks/start, /api/session/start (starts a real Claude/Codex session with real credentials), /api/session/say, /api/chat, /api/context, /api/objects/save, /api/uploads, /api/desktops/... GET /api/desktop/<id>/credentials returns the stored Mac login as plaintext JSON {'stored': true, 'username': ..., 'password': ...} from keychain service nexus-office-desktops."
  ],
  "goal": "Close the unauthenticated loopback trust so no local process can read the Office snapshot or run arbitrary shell as slowember.",
  "interpretation": "The first Nexus-wide red-team exercise found that the door's loopback trust is the whole ballgame. Any local process — a lane agent, a compromised dependency, any app — can read everything the Office knows and run arbitrary shell as slowember, because loopback is trusted with no credential and the only gate on /api/exec is a client-supplied boolean. This collapses every other boundary.",
  "owner": "Nexus Office chat",
  "requests": [
    {
      "source": "Aria, Nexus Office side chat, 2026-12-07 16:25 PT",
      "text": "we had issues with git lock stuff, stress test it to verify the fix actually works. same thing across the system. file a nexus wide stress test to identify potential issues, run edge cases, and overall stablize the system. this includes looking in detail at all the logs and records we have and seeing where we can use the data to improve the system. and this should be a regularly scheduled exercise, including prompt injection and hacking kind of tests too. red team the fuck out of it."
    }
  ],
  "schema": "vaults.issue/v1",
  "title": "Door trusts loopback unconditionally and /api/exec runs arbitrary shell as slowember with no auth (CRITICAL)"
}
```
<!-- /vaults.issue/v1 -->

</details>

