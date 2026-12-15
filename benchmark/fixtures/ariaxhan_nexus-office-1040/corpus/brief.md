## [mechanism] SSH-context test runs hang forever on signed git commits

Found by the work-supervision sweep 2026-11-14 ~22:40 PT while landing the nexus-office dirty tree (5 triage-rework files uncommitted since 21:27 PT).

**Mechanism:** `tests/test_trees.py::repo()` creates temp repos and runs a plain `git commit -qm base`. The commit inherits the Studio global config `commit.gpgsign=true` (gpg.format=ssh, signingkey set), so git shells out to `ssh-keygen -Y sign` — which blocks forever in an SSH session: no keychain/GUI path to approve or supply the key, 0 CPU, no timeout. The landing gate `scripts/test_changed.py` (pid 61725, started 22:01 PT) sat 36 minutes on that one commit (git pid 4000 + ssh-keygen pid 4002, both 0 CPU) with no verdict.

**Evidence (verified live on the Studio this run):**
- `git config --global --get commit.gpgsign` → `true`; `gpg.format=ssh`; `tag.gpgsign=true`.
- Hung tree at kill time: test_changed.py 61725 (36:11), unittest test_trees.py 3997 (31:13), git commit 4000 (31:13), ssh-keygen -Y sign 4002 (31:13) — all killed by the sweep, lane pid 1335 untouched.
- Re-run with `GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=commit.gpgsign GIT_CONFIG_VALUE_0=false` unblocks the gate (verdict pending at filing time).

**Fix (one of):** `repo()` in test_trees.py passes `-c commit.gpgsign=false` on its commit (mirrors the `-c user.name/email` it already passes), or `scripts/test_changed.py` exports the env override for its whole run. Either keeps signed commits in real repos untouched — this only affects temp test repos, which must never sign.

**Blast radius:** any SSH-context run of the gate or test_trees.py hangs indefinitely; the same trap bites any lane that runs tests over SSH. The sweep's dirty-tree landing (Part 1.7) was blocked three consecutive runs by this hang before the cause was identified.

## Acceptance

- [ ] `tests/test_trees.py::repo()` temp-repo commits never sign (pass `-c commit.gpgsign=false` on the commit, mirroring the `-c user.name/email` it already passes), or `scripts/test_changed.py` exports the commit.gpgsign=false override for its whole run
- [ ] An SSH-context run of the gate / test_trees.py completes with a verdict instead of hanging on `ssh-keygen -Y sign`
- [ ] Signed commits in real repos untouched - the change affects temp test repos only

