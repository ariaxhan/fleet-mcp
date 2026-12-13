## What
Aria asked Dec 5 20:22 PT: if Muse had not fixed it, would Nexus just have been broken forever. The Office door (com.aria.office-serve) was down (nothing listening on 8790, last exit code 1) while the launchd job still showed state running. The news function was broken because the whole Office app was down. Muse restarted it and it came up healthy.

## Root cause
The launchd job runs a jobrun wrapper (bash) that starts the Python server. KeepAlive restarts the job only when the wrapper exits. The wrapper does exit when the server dies, so the job does restart, but if the server crashes on startup the job just restarts into the same crash, and the door stays effectively down. Nothing verifies the door is actually serving HTTP, and nothing alerts or restarts it when it is not. The only reason it got fixed is that Aria noticed news was broken and reported it.

## Acceptance
- [ ] A periodic health check verifies the door is actually serving (HTTP 200 on /api/health). If it is not serving, the door is restarted automatically.
- [ ] If the door fails to come up healthy after a restart, an issue is filed (or an alert is raised) so the outage is visible instead of silent.
- [ ] Verified live: stop the server process (kill the Python server, leave the wrapper) and confirm the door comes back healthy on its own without a manual restart.

