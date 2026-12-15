Owner: Nexus Office chat.

In one line: Remove the separate Issues tab and put the filter and sort controls on the blue "All open work" card's detail view instead, parallel to the Needs You page.

Goal: Aria taps the blue "All open work" card on Summary and gets the full open-issue list with the same filter and sort controls as Needs You. There is no separate Issues tab. The card detail is the one place to see, filter, and sort all open work.

Why: Aria, Dec 2 ~21:35 PT, iOS (screenshots): "i want the blue card to be the one updated w filters. remove the separate issues tab." The Issues tab (built by #1382, commit d1c82ce) is a fifth tab she does not want. The blue card is the surface she already uses.

Origin: Aria's order above, in main chat. Supersedes the tab approach of #1382 (closed; the tab it built is removed by this issue). #1378 (Needs You shows ALL open work) stays open and separate; this issue does not change the Needs You page.

Context: the data already exists. GET /v1/summary includes the `all_open` card from client/office_open_work.py card(). CardDetailScreen (app/Shared/SummaryViews.swift) routes id "needs"/"needs_tim" to NeedsScreen and everything else to a flat `plain` list. IssuesScreen (same file) already has the grouped-by-repo list (collapsible repo sections, per-repo counts) but no filters, and it is only reachable as a tab. NeedsScreen has the control row: Owner chip (Aria/Tim/All), Repo chip (All + sorted repos), Age menu (Any age / Over 1 day / Over 3 days / Over 7 days), Sort chip (Age/Priority/Repo), with the filter/sort comparators in its `items` computed property.

Spec:
1. Remove the Issues tab.
   - iOS: app/Shared/OfficeShell.swift TabView, remove the fifth tabItem (label "Issues"). OfficeTab enum (app/Shared/Summary.swift) drops `case issues`.
   - Mac: app/Shared/OfficeShell.swift NavigationSplitView sidebar List, remove the fifth row; the detail switch drops `case .issues`.
   - Delete IssuesScreen and the `issuesStack` view. Remove the `--screen issues` deep-link case in OfficeShell.applyScreenArgument.
2. The blue "All open work" card's detail view is the grouped list with filters.
   - CardDetailScreen routes id "all_open" to a new AllOpenWorkScreen view (in SummaryViews.swift or a new file). It reads `model.data?.card("all_open")`.
   - AllOpenWorkScreen reuses the IssuesScreen grouped-by-repo rendering (one collapsible section per repo, repo name + count, rows show title, repo/number, state, held-by/why where recorded, never invented) and adds the NeedsScreen control row above it.
3. Filter and sort controls parallel to NeedsScreen, applied to the all_open pool.
   - Repo chip: "Repo: All" plus every repo in the pool, sorted; filters to that repo when one is picked.
   - Age menu: "Any age", "Over 1 day", "Over 3 days", "Over 7 days"; filters to issues at least that old.
   - Sort chip: "Age", "Priority", "Repo"; Age = oldest first, Priority = by runner priority then age, Repo = by repo then age (same comparators as NeedsScreen).
   - Owner chip: "Owner: Aria / Tim / All" where the item owner is known from the runner DB task; items with no recorded owner count as Aria's queue for the "Aria" choice and appear under "All".
   - The grouping (one collapsible section per repo, repo name + count) applies AFTER the filters, so a filtered view shows only the matching repos and counts.
4. The card header (count, caption, as-of) stays as it is. When the inventory has gaps the card already carries the error text; show it, never a silent partial list. (Note: repos no identity can read are excluded from the inventory entirely by the server fix in 3362bd8/35f7ac1, so they do not appear as errors.)
5. Tapping an issue opens its detail through the existing OfficeRoute.item / ItemDetailScreen path, the same as in NeedsScreen and IssuesScreen.

## Acceptance
- [ ] The Issues tab is gone on iOS (tab bar) and Mac (sidebar); no `issues` tab, route, or deep-link case remains.
- [ ] Tapping the blue "All open work" card opens a detail view listing every open issue across all registered repos, grouped by repo with a per-repo count. Per-repo counts and the total match the runner DB and GitHub (the all_open card value).
- [ ] The detail view carries the same filter and sort controls as the Needs You page (Repo chip, Age menu, Sort chip with Age/Priority/Repo, Owner chip), and each control filters/sorts the all_open pool with the same semantics as NeedsScreen.
- [ ] Filtering by repo, age, or owner narrows the list and the per-repo counts; sorting reorders within and across the repo sections as in Needs You.
- [ ] Each row shows title, repo, state, and held-by/why where recorded (never invented).
- [ ] Tapping an issue opens its detail.
- [ ] The list updates live from the /v1/summary all_open card (no stale snapshot). When the inventory is incomplete the view says so.
- [ ] The Needs You page behavior is unchanged; #1378 stays open and separate.

Non-goals:
- Do not change the Needs You page, the runner intake, or the repo registry.
- Do not add a new server endpoint.

