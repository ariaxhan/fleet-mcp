## Defect
A reply worker that dies while its message is still working leaves no record of how it died. `recover()` then labels every such death 'Interrupted by repeated Office restarts', which was wrong for the Nov 17 c-1164 failure: the door process itself (pid 55690) was SIGTERMed by jobrun during deploy restarts (receipts show six SIGTERM stops 19:32 to 20:09 PT Nov 17; err.log line `jobrun: line 459: 55690 Terminated: 15`), the answer ran in-process then, and the old code had no resume path, so it failed immediately with 0 resumes. The same signature hit probe traffic twice Nov 16. The detached-worker fix (5e5be61) and resume logic (9481465) landed the same evening, and a live restart-survival test Nov 21 passed: a probe reply completed across a door kickstart with its original worker, 0 resumes. But the next worker death will still be mislabeled, because nothing records the exit cause.

## Fix
The reaper thread in `_start` records the worker exit code on the reply when it exits while still working (negative means killed by that signal), plus a plain death note. `recover()` keeps that note when it resumes or fails a reply, and derives one from the exit code when the reaper never ran. No exit code recorded means the Office itself restarted while the reply was in flight.

## Acceptance
- [ ] A worker killed by SIGTERM while its reply is working leaves exit_code -15 and a death note naming SIGTERM on the reply
- [ ] `recover()` keeps the recorded death note on resume and on failure, and derives one from the exit code when the reaper never ran
- [ ] A worker that completes normally leaves no exit_code and no death note on its reply
- [ ] `npm test` and `npm run shot` pass
- [ ] Verified live: a probe ask survives a door restart, and a deliberately killed probe worker is resumed with its cause recorded

Owner: Nexus Office chat.
Completion surface: the reply record in office-ask.json carries exit_code and death; the live kill test above.
