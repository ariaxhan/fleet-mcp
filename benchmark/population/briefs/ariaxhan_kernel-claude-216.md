👀 in review · fix on branch fix/guard-precision-and-autocorrect (9.5.2)

**One line:** in a 14-day audit of 1235 errored tool calls, KERNEL and vault guards were the largest error class (23%), and the top guard-bash classes were 100% false positives.

| Guard class | Blocks | True positives |
|---|---|---|
| keychain read + curl (https Authorization header) | 15 | 0 |
| force-delete of an already-merged branch | 17 | 0 |
| "root or home" rm check tripped by a bare `/` inside a data heredoc | 6 | 0 |
| a guarded phrase inside a string literal of an analysis script | 4 (this session alone) | 0 |

- [ ] Review the precision rules in the PR (keychain: block only body/upload, plaintext http, raw IP, nc/sftp; branch: allow when merged into HEAD or upstream; rm: segment-scoped on the data-stripped view; heredoc: code only with an executor primitive)
- [ ] Confirm the 8 new guard tests and the re-pinned checksum

<details><summary>Evidence</summary>

Report with scanners: Vaults `_meta/research/tool-syntax-failure-taxonomy-2026-08-26.md`. Sample battery: 5 must-pass shapes now pass, 7 must-block shapes still block. Corpus runner green.
</details>
