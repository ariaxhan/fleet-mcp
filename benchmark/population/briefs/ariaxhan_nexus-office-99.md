Parent: #94. Prerequisites: #93 and the sandbox scheduler issue under #94.

Deliver one browser probe for the deployed PWA.

Done:
- The probe opens the sandbox app in the canonical browser, starts the designated media asset, and verifies playback progress.
- It validates manifest retrieval, required manifest fields, service-worker registration, offline app-shell load, and installability criteria.
- It records browser version, route, console errors, and screenshots on failure.
- It creates no customer data and clears browser state after the run.
- One repository check covers playback, offline shell, and a missing installability requirement.