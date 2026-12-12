# Fleet adoption checkpoint, 2026-12-12

Status: incomplete. Waits on ariaxhan/fleet-mcp#33 for the preregistration freeze,
then protocol-compliant measurement and independent verification. No publication,
deployment, issue comment, or issue closure was performed in this attempt.

## Reconciliation

- Attempt base is `65685233fdb0195373330e7f9c9d505d5580773a`. It already contains
  the issue-list optimization, recall scheduling files, and historical pilot
  transcripts. Do not repeat these effects. The previous attempt log exists at
  `/Users/slowember/Library/Application Support/runner/attempts/1749-1797091945/agent.log`;
  it reports completion, but the runner rejected protected sibling publication
  of `runner/sdk_policy.py`. No task checkpoint was present in the supplied
  previous-attempt directory or this repo's `_meta` tree.
- Production `/version` returned `855e20052603c530224121b4617d33bcad525caf`
  in this attempt. Deployment remains for the trusted runner; source tests do
  not establish a deployed fix.
- `launchctl list com.aria.fleet-mcp-recall-sync` reported LastExitStatus 0.
  `/tmp/fleet-mcp-recall-sync.log` contains successful sync records at
  16:13:36Z, 16:17:37Z, and 16:21:38Z. Existing scheduling was not reinstalled.
- `live-node-2026-12-12.json` captures an initialized real MCP tools/call:
  recall succeeded without `allow_stale`; issue_list returned
  `deadline_exceeded` with `isError=true` despite HTTP 200. This is an
  operational check, not a measurement arm. The two-call recall acceptance
  check ten minutes apart remains unverified. No timed polling was started.
- Python urllib's initial request was rejected by Cloudflare signature policy;
  `live-2026-12-12.json` preserves that failure. A standard Node fetch client
  with an initialized MCP session supplied the application-level observation.
- Global runner prompts originate in protected `runner/sdk_policy.py` through
  `runner/sdk_binding.py`. Sibling `runner/land.py` protects every `runner/`
  path. No sibling edits were made and no alternate policy path was created.
  Repo AGENTS.md now gives Fleet preference for this covered personal repo.
  Global lane guidance still requires owner publication through the trusted
  runner policy process. No post-change real lane transcript is claimed.
- The historical pilot violated the preregistration rule. Raw data remains
  unchanged. Its report now labels it excluded; the unsafe driver refuses to
  run. `git ls-remote --tags origin bench-prereg-v1` returned no matching tag,
  and `gh issue view 33 -R ariaxhan/fleet-mcp --json state,title` returned OPEN.
  No replacement measurement or result publication is authorized before that
  dependency and independent verification are satisfied.

## Validation

`npm ci`, `npm test`, and `npm run typecheck` passed in this attempt. The test
runner reported 87 tests passed, no failures, and forward migrations passed.
`zsh scripts/pilot-measure.sh /tmp/unused-pilot` exits 1 with NOT RUN before
creating an output directory or launching a model.

Local shadow comparison skipped: no existing failing isolated credential-free
acceptance test covers this documentation and retired-driver correction. Live
adoption, deployment, and experiment acceptance need credentials or external
state. No local output was applied or graded.

## Remaining acceptance

1. Trusted runner deploys the existing issue-list change and verifies live
   tools/call results. Verify scheduled recall twice ten minutes apart as a
   separate sampling job, rather than an idle attempt.
2. Owner publishes global runner prompt preference; capture an actual covered
   non-TBS attempt using Fleet after the change.
3. After #33, execute its frozen measurement protocol, independently verify,
   and let the trusted runner attach the report path to #55. Existing excluded
   transcripts cannot fulfill this acceptance item retroactively.

Personal-project corpus only. No excluded systems were accessed.
