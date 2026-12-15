FIX RECEIPT — LANDED AND VERIFIED (Nexus, 2026-10-25). Lane fix-650d's verified patch landed as commit f7db755ea84fecfa24d28e75fa8c38282a62cfba on nexus-office main (also on aria/650d-watch-desks) and deployed via deploy-release.sh: release .nexus-office-release-f7db755 is live (deploy receipt: e52eb5c -> f7db755). The lane's tests re-ran at landing: client/office_api.test.py OK.

Acceptance, verified on a NORMAL-state snapshot (built_at 2026-10-25T19:27:58Z, fleet active — not a post-restart skeleton; the first post-deploy read did catch the rebuild window with refreshing:true and was NOT used as evidence):
- MacBook peer vantage: GET /api/watch 200, 15,331 bytes in 0.14s, complete and parseable (was 116,160 bytes, truncating). Desks carry bounded 10-row previews per bucket.
- VM-proxy vantage: GET /api/watch 200, 15,331 bytes (identical), parseable, 3 desks.
- Collection route: GET /api/watch/desk?id=nexus&bucket=stalled returns count 130 with 130 items, through the final item — full bucket membership is reachable; nothing was silently dropped.
- /api/health: ok:true, snapshot_fresh:true, revision f7db755.

The payload is 86% smaller with every item preserved: previews + exact counts in the watch response, complete lists one fetch away per bucket. Closing as fixed-verified.