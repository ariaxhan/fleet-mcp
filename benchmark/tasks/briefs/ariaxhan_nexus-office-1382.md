Owner: Nexus Office chat.

In one line: Add an "All open work" page to the Office app that lists every open issue across every registered repo, broken down by repo, with the same filter and sort controls as the Needs You page.

Goal: Aria can open the Office app and see all open issues at a glance, grouped by repo, without digging into the Needs You detail. Today the only all-open-work view is buried inside the Needs You card detail as a flat list, so she has no easy way to see what is open.

Why: Aria, Dec 2 ~18:06 PT, iOS: "and i still dont have an easy way to see what issues are open just all of them. make an issues tab honestly breakdown by repo or smth this is so annoying."

Origin: Aria's order above, in main chat. Related: nexus-office #1378 ("Needs You page shows ALL open work across every registered repo", OPEN). Difference: #1378 is about the Needs You page surfacing every open issue; this issue is a dedicated "All open work" page broken down by repo. Both use the same underlying data. This tab does not replace #1378, and it does not change the Needs You page.

Context: the data already exists. GET /v1/summary includes the `all_open` card from client/office_open_work.py card(). That collector fetches every open issue from GitHub across all registered repos (registry via inventory.registry_rows() plus runner config repos plus workspace repos), with a durable cache (all-open-work.json, TTL 300s) and a background refresh. GitHub open state is the denominator, not runner intake. Each item carries title, repo, state (open, blocked, hold, running, queued, merged from the runner DB task where present), note (held-by and why where recorded), url, labels, task_id, owner, and options. Held-by is never invented: when not recorded the server already says "not recorded". The repo set follows the runner registry, so repos added by the registration work appear automatically.

Current UI: the all-open-work list lives inside the Needs You card detail only (app/Shared/SummaryViews.swift, the "All open work" section, shown only when id == "needs"). It is a flat list sorted by state then repo, not grouped by repo, and it is not a top-level surface.

Spec:
1. New "All open work" page alongside Summary, Chat, Browse, Feed.
   - iOS: app/Shared/OfficeShell.swift TabView, add a fifth tabItem (label "All open work"). OfficeTab enum (app/Shared/Summary.swift, line 232) gains `case issues` (case name may stay `issues`; the visible label is "All open work").
   - Mac: app/Shared/OfficeShell.swift NavigationSplitView sidebar List, add a fifth row labeled "All open work"; the detail switch gains `case .issues`.
   - Content is a new AllOpenWorkScreen view (in SummaryViews.swift or a new file) that reads `model.data?.card("all_open")`.
2. Grouped by repo: one section per repo, repo name as the header with its open-issue count. Repos sorted alphabetically. Sections are collapsible, matching the existing collapsible group pattern in CardDetailScreen.
3. Filter and sort controls parallel to the Needs You page (NeedsScreen in SummaryViews.swift): the same horizontal control row, same chips and menus, same semantics, applied to the all_open pool instead of the needs pool.
   - Repo chip: "Repo: All" plus every repo in the pool, sorted; filters to that repo when one is picked.
   - Age menu: "Any age", "Over 1 day", "Over 3 days", "Over 7 days"; filters to issues at least that old.
   - Sort chip: "Age", "Priority", "Repo"; Age = oldest first, Priority = by runner priority then age, Repo = by repo then age (same comparators as NeedsScreen).
   - Owner chip: "Owner: Aria / Tim / All" where the item owner is known from the runner DB task; items with no recorded owner count as Aria's queue for the "Aria" choice and appear under "All".
   - The grouping (one collapsible section per repo, repo name + count) applies AFTER the filters, so a filtered view shows only the matching repos and counts.
4. Each issue row shows: title; repo and issue number (for example `nexus-office#1378`); state (open, blocked, hold, running, queued) from the runner DB task where present, else "open"; and who it is waiting on / held by and why, from the runner DB task note and the issue hold evidence (office_open_work.item() note). Do not invent held-by; when not recorded, show "not recorded".
5. Tapping an issue opens its detail through the existing OfficeRoute.item / ItemDetailScreen path, the same as tapping an issue in the All open work section. Issues with a runner task keep their answer and options behavior; issues without one open the GitHub issue.
6. Live data: the tab reads the same `all_open` card from GET /v1/summary. No new endpoint is required. The tab must show the same count as the runner DB and GitHub. When the inventory is incomplete, show the gap and error text the card already carries (open.error), never a silent partial list.
7. The tab header shows the total open count and the number of registered repos (from the all_open caption: "{N} open issues across {M} registered repos"), plus the as-of timestamp.
8. Add a `--screen issues` deep-link case in OfficeShell.applyScreenArgument for screenshots and tests, consistent with the existing --screen cases.

## Acceptance
- [ ] The "All open work" page renders on iOS (tab bar) and Mac (sidebar).
- [ ] It lists every open issue across all registered repos, grouped by repo with a per-repo count. Per-repo counts and the total match the runner DB and GitHub (the all_open card value).
- [ ] Each row shows title, repo, state, and held-by/why where recorded (never invented).
- [ ] Tapping an issue opens its detail.
- [ ] The page carries the same filter and sort controls as the Needs You page (Repo chip, Age menu, Sort chip with Age/Priority/Repo, Owner chip), and each control filters/sorts the all_open pool with the same semantics as NeedsScreen.
- [ ] Filtering by repo, age, or owner narrows the list and the per-repo counts; sorting reorders within and across the repo sections as in Needs You.
- [ ] The list updates live from the /v1/summary all_open card (no stale snapshot). When the inventory is incomplete the tab says so.
- [ ] The Needs You page behavior is unchanged; #1378 stays open and separate.

Non-goals:
- Do not change the Needs You page, the runner intake, or the repo registry.
- Do not add a new server endpoint. Note: if the open-issue count grows large enough that the single all_open payload is a problem, pagination is a follow-up, not part of this issue.

