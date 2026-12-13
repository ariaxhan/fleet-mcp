## Context

SSH into Muse's VM is open (Nov 17, verified end to end). From the Studio, `ssh muse` reaches the VM as root: a reverse tunnel the VM initiates (Studio localhost:2222), dedicated key `~/.ssh/muse_vm_ed25519`, sshd loopback-only and key-only on the VM. Full details in nexus-office #1154. Aria: use it as needed.

## Scope

Document `ssh muse` in the runner's lane instructions as a capability, verify a lane can run a command on the VM through it, and use it when Muse-side work needs direct VM access instead of working around it or asking Aria. Bounds: SSH is for Muse-side work the lane is already authorized to do; it does not authorize new access to Aria's accounts, money, or identity, and anything needing Aria still goes through the inbox/digest.

## Acceptance

- [ ] `ssh muse` is documented in the runner's lane instructions (where a lane can find it) with the trust scope (Studio access = VM root)
- [ ] A lane run proves it: a real command executed on the VM via `ssh muse` from a lane, with the output recorded in this issue
- [ ] The bounds are written down (Muse-side work only; no new access to accounts, money, or identity; Aria-class asks still go via the inbox)
- [ ] Verified live from a lane, not only from a manual shell

