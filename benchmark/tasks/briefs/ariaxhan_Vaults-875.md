Owner: Nexus Office chat

Origin: `com.vaults.doctor` disk check (`_meta/services/vaults-doctor.sh:57-61`, policy `_meta/reference/runtime/storage.md`: internal disk keeps 25% free). Studio `/System/Volumes/Data` was 22% free on 2026-11-16 (df: 208Gi free of 926Gi). Recent recovery commits 1a4e199cb8, fac0d32af5, 33fb60e7f4; the threshold-lowering commit (#873) was reverted in 09ac34a424, so the 25% bar stands. Supersedes #872, #873, #874, #876.

## Acceptance
- [ ] Studio internal disk is at or above 25% free (`df -h /System/Volumes/Data`), reached by offloading repos/data per storage.md, not by lowering the threshold
- [ ] The largest consumers that moved are named in a comment on this issue with before/after sizes
- [ ] Two consecutive scheduled `com.vaults.doctor` runs report `0 failed` in `~/Library/Application Support/nexus-jobs/logs/com.vaults.doctor.log`

SURFACE OF RECORD: `com.vaults.doctor.log` on the Studio (no visible web surface).


