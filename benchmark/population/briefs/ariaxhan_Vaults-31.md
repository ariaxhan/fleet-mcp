❓ **Needs a decision**

**In one line:** macOS keeps its own list of switched-off jobs, the health check cannot see it, so a job you turned off and a job that is quietly broken look identical.

| | |
|---|---|
| Jobs affected when found | 8 |
| What `jobctl status` said | nothing wrong |
| What `launchctl list` said | nothing at all |
| How it actually surfaced | a sync tried to install them and every bootstrap failed |

```mermaid
flowchart TD
    A["job registry<br/>says enabled"] --> B["jobctl status"]
    C["launchd disabled list<br/>says off"] -.->|"never read"| B
    B --> D["reports fine"]
    C --> E["job never runs"]
```

This is the false-green class the job runner was built to eliminate, hiding in the one place it does not look.

**The decision:** a deliberately disabled job and a broken one need to look different. Options:

| option | means |
|---|---|
| Read the disabled list and show it as its own state | honest, and a deliberate disable stops looking like a fault |
| Treat any disable outside the registry as drift | louder, but it would nag about jobs switched off on purpose |
| Mirror disables into the registry | one source of truth, but the registry then has to be edited to switch a job off |

**What I need**
- [ ] Which of the three, or something else
- [ ] Whether a hand-disabled job should be reported at all, or stay silent because it was intentional

**CHECK:** switch a job off by hand, then confirm `jobctl status` names it as deliberately off rather than reporting it healthy or missing.

<details><summary>How to see it</summary>

```sh
launchctl print-disabled "gui/$(id -u)" | grep disabled
```

Signature when it bites: the plist exists on disk, the label is absent from `launchctl list`, and bootstrap fails with `Bootstrap failed: 5: Input/output error`. That reads like a broken plist and is not.

`jobctl` itself never issues `disable`; it only uses `bootout` and `bootstrap`. So a disable always comes from outside it, which is exactly why it cannot currently account for one.
</details>

<!-- seed:06-jobctl-disabled-blind-spot -->