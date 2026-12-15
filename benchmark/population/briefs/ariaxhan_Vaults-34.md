⛔ **Blocked on you**

**In one line:** the phone-to-vault capture path is fully built and has processed exactly zero items since it was created on 25 July, because the iOS Shortcut that feeds it does not exist, and the job heartbeats green anyway.

| | |
|---|---|
| Job | `com.aria.mobile-capture`, enabled, every 300s |
| Last exit code | 0 |
| Items ever processed | **0** |
| Watch folder created | 2026-07-25 |
| Notes in the vault from a phone capture | **0** |

```mermaid
flowchart LR
    A["iOS Shortcut<br/>DOES NOT EXIST"] -.->|"never writes"| B["iCloud<br/>VaultCapture/"]
    B --> C["launchd watcher<br/>every 5 min"]
    C --> D["queue empty"]
    D --> E["exit 0<br/>GREEN"]
    style A fill:#fee,stroke:#c00
    style E fill:#efe,stroke:#0a0
```

The script says so itself, deliberately: *"The Shortcut not existing yet is fine: the folder is just empty and this heartbeats green."* That was a reasonable choice while building. A month later it is the reason nobody noticed.

**Why this is urgent now.** It blocks the acceptance test for the whole intake goal: *"something captured on your phone, with no manual step, ends as an issue in a sensible repo."* That cannot be proven end to end while nothing can arrive from the phone. #29 inherits the same problem.

**This is the same false-green class as #31, by a different mechanism.** #31 is a job that is registered but switched off. This is a job that runs perfectly and has no input. Both report healthy.

**What I need**
- [ ] Install the iOS Shortcut that writes into iCloud Drive → `VaultCapture/`. This is the one step only you can do; it is on your phone.
- [ ] Then drop one test capture so the path can be proven live rather than assumed

**What I can do without you**
- [ ] Make an empty-forever queue visible: if the watcher has processed nothing since it was created, that is a distinct state, not health
- [ ] Provide the Shortcut recipe so installing it is a two-minute job

**CHECK:** a file dropped into `VaultCapture/` from the phone appears as a note in `CollabVault/inbox/raw/` within five minutes, and `jobctl status` distinguishes "watching, nothing has ever arrived" from "watching, healthy".

<details><summary>Verified 2026-08-25, not recalled</summary>

```
$ ls -la ~/Library/Mobile\ Documents/com~apple~CloudDocs/VaultCapture
drwxr-xr-x  3 slowember  staff   96 Jul 25 00:46 .
drwxr-xr-x@ 2 slowember  staff   64 Jul 25 00:46 .processed

$ ls -A ~/Library/.../VaultCapture/.processed | wc -l
0

$ tail ~/Library/Logs/mobile-capture/ingest.log
(no such file: nothing has ever been processed)

$ grep -l "source: mobile-capture" CollabVault/inbox/raw/*.md | wc -l
0

$ tail -2 _meta/logs/jobs/com.aria.mobile-capture.log
=== jobrun com.aria.mobile-capture exit 0 ===
```

The transport is `_meta/services/mobile-capture-ingest.sh` (iCloud Drive folder watched by launchd). The mechanism itself looks sound: type inference, frontmatter stamping, binaries to `inbox/raw/assets/`, originals moved to `.processed/` for idempotency, `.icloud` placeholder handling with `brctl download`. None of it has ever run on a real item.

The 12 files currently in `CollabVault/inbox/raw/` are all dated 2026-08-14 and come from the research hunt jobs (`content-extractor`, `creative-spark`), not from a phone. Zero carry `source: mobile-capture`.
</details>