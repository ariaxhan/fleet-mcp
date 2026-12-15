Aria's order (2026-10-15, via main): implement the determinism package for the shared substrate, generalized from the Matra coordinator shape. This issue is item 1 of 3.

BUILD: an explicit intake state machine for coordinator work on the substrate (Tower + jobrun + door classification), with states FILED → CLAIMED → RECEIPT → VERIFIED → CLOSED and a time bound per state:
- FILED → CLAIMED: 2 h for tower-v2/ready queue items (a claim = the coordinator receipt the Watch classifier already reads — reuse client/office_work.py's claim/activity signals; do not invent a second claim surface).
- CLAIMED → RECEIPT: the lane's bound (default 24 h; a commission may set its own in its body).
- RECEIPT → VERIFIED: 1 h (verification is a surface read by the verifier, never the lane's word — the receipt grammar is item 3 of this package).
- VERIFIED → CLOSED: the verification act itself closes.
An item exceeding its state's bound raises a fault ON THE MECHANISM: an auto-filed issue (dedupe by item) naming the item, the state, and the overrun — never a note in a chat, never a line in a report.

EXISTING MACHINERY (extend, never duplicate — a parallel tracker is a failed build): the Watch classifier (client/office_work.py, live 2026-10-15) already computes claim/activity state per issue; the Tower ledger already records task/flight transitions; self-repair (#273) already implements fault → repair → proof for plans. The state machine is the shared lifecycle these surfaces read; state lives in issues + ledger events, per the canonical pair (issues = truth for work, commits = truth for what happened).

ACCEPTANCE = LIVE DEMONSTRATION, not a design doc: a probe issue filed on this repo walks the full lifecycle end-to-end on the real machinery (claim by a real coordinator path, receipt, verification read, close), and a second probe left unclaimed past its bound produces the mechanism-fault issue automatically. Both demonstrations linked from the closing comment.
