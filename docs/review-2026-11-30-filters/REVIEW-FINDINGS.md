# Review findings: column filters (1.1.0)

Scope: code review and functional test of the column filters and the "select and delete only the matching dashboards" feature, plus conformance with [reference-tool-conventions](https://github.com/dhis2-utils/reference-tool-conventions). The static review was done twice: once by the author of the change, once independently without the author's notes. Functional results are in [UI-TEST-RESULTS.md](UI-TEST-RESULTS.md).

Baseline before the change: `pnpm lint` (ESLint, Prettier, tsc) and `pnpm test` (8 tests) passed. After: `pnpm run lint` (Ultracite), `pnpm exec tsc --noEmit` and `pnpm test` (27 tests) pass.

## Fixed in this branch

### HIGH

**H1. A day value the browser rejects turned the filter off without a message.** The first version used `type="number"` inputs. For text a number input cannot parse (`36o`, `365e`, `1-`), the browser reports an empty value, so the filter state became empty while the field still showed the text. The table then showed every dashboard, and "Select all" selected them all. Fixed: the day filters are text inputs (`src/components/DashboardFilters.tsx`), so the text reaches `parseDays`, which shows **Enter a whole number of days** and matches nothing. Covered by the unit tests and the `superuser-invalid-days` e2e flow.

### MEDIUM

**M1. Dashboards no longer listed stayed in the selection state.** The selection was pruned only when a filter changed. A dashboard dropped by a new check result (or a day count passing a filter value overnight) stayed selected in state, and came back selected, possibly on another page, when it was listed again. Deleting used the listed rows only, so it was never deleted while hidden, but it could be deleted unnoticed after it reappeared. Fixed: `src/components/DashboardTable.tsx` prunes the selection to the listed rows whenever they change, and "Select all N matching" replaces the selection instead of adding to it.

**M2. The header checkbox selected every page.** Users expect the header checkbox to select the current page, and selecting hundreds of dashboards should be an explicit action. Fixed: the header checkbox selects the current page; **Select all N matching** above the table selects every page and says how many.

**M3. A selected dashboard that a push analysis started to use was still sent for deletion.** The server refused it, so nothing was lost. Fixed: `idsToDelete` in `src/lib/filters.ts` leaves out rows a push analysis uses. Unit tested.

**M4. Filter inputs had no accessible names.** Fixed: each input in the filter row has an `aria-label`. The public access filter (`MultiSelect`) has no way to set one in @dhis2/ui 10; the column header is directly above it. Left open, see L2.

### LOW

- "1 dashboards" in the count. Fixed with a singular form.
- The selected count was concatenated to the match count in code, which translators cannot reorder. It is a separate element now.
- The error under a day filter used `role="alert"`, which announced it while the user was still typing. It uses `aria-live="polite"` now.
- The selection and delete logic had no unit tests. `keepSelected` and `idsToDelete` are pure functions in `src/lib/filters.ts` with tests.

### e2e suite (existing problems)

- The suite defaulted to a team-internal test user and wrote seed state to a file. Both break the e2e contract. It now has no defaults and records state in the dataStore.
- A test user who ran an integrity check could not be deleted: DHIS2 keeps the once-off `DATA_INTEGRITY_DETAILS` job configuration with the user as `lastUpdatedBy` (foreign key `fk_lastupdateby_userid`). The old suite did not try to delete its users. The cleanup now deletes those jobs first.

## Conformance with reference-tool-conventions

Done in this branch:

- Ultracite on Oxlint and Oxfmt with the template configs, `AGENTS.md` and the Claude Code hook (LINTING.md).
- `ci.yml` and `release.yml` match the App Platform templates, including the separate typecheck and the safe re-run of the release step.
- `.sonarcloud.properties` has all four properties.
- App key `tool-dashboard-pruner`, owed from the October 2026 cleanup round, with the `### Upgrading` note (NAMING.md). After this release, remove the entry from the table in NAMING.md and from `key_fixes_owed` in `conventions.yaml`.
- Author `HISP Centre - University of Oslo`, and a description without the word "tool".
- User documentation in `docs/user/` with the required anchors, and a README that covers the developer topics (DOCS.md).
- `e2e/run.sh` contract version 1, with the warning first in `e2e/README.md` (TESTING.md).
- No team-internal dev tooling strings in the repo.

Not changed:

- The actions are on the current pins, not the `next` majors.
- The maturity badge is raised to Validated by the maintainer. The evidence the review checks: the v1.0.0 release has its bundle attached, CI is green on `main` (`e26ce1f`), the e2e suite passes on 2.41, 2.42 and 2.43, there is no open HIGH finding, and the README and user documentation are complete.
- `docs/review-*` folders are review history, as in the earlier review. DOCS.md does not cover them.

## Open

**L1. The page goes back to page 1 when the rows change** (`autoResetPageIndex`), for example after a delete. Acceptable; a user working through page 7 has to page forward again.

**L2. The public access filter has no accessible name** (see M4). Fix when @dhis2/ui supports one, or wrap it in a labelled element.

**L3. The e2e day-filter flow can be off by one near midnight.** It computes expected ages in Python at a different moment from the app. Run it away from midnight server time, or allow a difference of one day at the threshold.

**L4. Filters are not kept** when the user switches check or opens the tool again. Documented under known limitations.

## Claims investigated and rejected

- _A dashboard hidden by a filter can be deleted._ No: the delete list comes from the listed rows, the confirmation window gets that list when it opens, and the filters and the check cannot change while it is open.
- _Switching check keeps the selection._ No: the table is keyed by check and remounts.
- _A double click on Delete deletes twice._ `isDeleting` is set before a second click arrives. Even if it were not, the same ids would be sent again and answer 404.
- _"Select all" covers rows outside the filter._ No: the table's core row model is the filtered list, so `getCoreRowModel()` holds only matching rows.
