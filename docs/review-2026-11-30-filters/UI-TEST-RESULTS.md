# UI test results: column filters (1.1.0)

The `e2e/run.sh` suite ran against the built bundle (`tool-dashboard-pruner-1.1.0.zip`), installed on throwaway instances restored from the Sierra Leone and Lao HMIS demo databases. Each run installed the app, seeded its own dashboards, users and roles, ran the flows as a superuser, a user with `F_PERFORM_MAINTENANCE` and a user without it, cleaned up and uninstalled the app. After every run the dataStore record was gone and no test object was left.

| Database     | DHIS2    | Passed  | Duration |
| ------------ | -------- | ------- | -------- |
| Sierra Leone | 2.41.11  | 16 / 16 | 40 s     |
| Lao HMIS     | 2.41.11  | 16 / 16 | 49 s     |
| Sierra Leone | 2.42.7.1 | 16 / 16 | 41 s     |
| Lao HMIS     | 2.42.7.1 | 16 / 16 | 52 s     |
| Sierra Leone | 2.43.2.1 | 16 / 16 | 41 s     |
| Lao HMIS     | 2.43.2.1 | 16 / 16 | 50 s     |

2.41 serves the app at the top level; 2.42 and 2.43 inside the global-shell iframe. The suite handles both.

## Flows

| Test id                                 | What it checks                                                                                                                                                                                                                                                                                                                       | Result          |
| --------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | --------------- |
| `superuser-default-check`               | Row count for "Dashboards with no items" equals the API's count; the filter row is shown                                                                                                                                                                                                                                             | Pass on all six |
| `superuser-not-viewed-check`            | Same for "Dashboards not viewed in one year": 34 on Sierra Leone, 185 on Lao HMIS                                                                                                                                                                                                                                                    | Pass on all six |
| `superuser-filter-name`                 | Name filter, case-insensitive; public view-only access labelled **Public (can view)**                                                                                                                                                                                                                                                | Pass on all six |
| `superuser-filter-public-access`        | Name and public access filters combined give one row; **Clear filters** restores the full list                                                                                                                                                                                                                                       | Pass on all six |
| `superuser-filter-days-match-api`       | Created and last viewed "at least" filters, at the median age, and **Never viewed only**, each against counts computed from the API (for example Lao HMIS: created ≥ 1362 days, 110 rows; last viewed ≥ 998 days, 101 rows; never viewed, 9 rows)                                                                                    | Pass on all six |
| `superuser-invalid-days`                | `36o` in a day filter shows **Enter a whole number of days** and an empty table                                                                                                                                                                                                                                                      | Pass on all six |
| `superuser-open-link`                   | **Open** points at the dashboard in the Dashboard app and answers 200                                                                                                                                                                                                                                                                | Pass on all six |
| `superuser-single-delete`               | Delete one dashboard; the API answers 404; the filter is kept and the row is gone after the check reruns                                                                                                                                                                                                                             | Pass on all six |
| `superuser-select-matching-and-delete`  | At page size 5, **Select all N matching** selects the matching test dashboards on both pages (5 up to 2.42, where one is blocked by a push analysis; 6 on 2.43). Narrowing the name filter to the private ones leaves 3 selected; the confirmation lists those 3; after deleting, the API has them gone and the 3 others still there | Pass on all six |
| `superuser-delete-then-switch-check`    | A dashboard deleted under one check is not listed by the other check                                                                                                                                                                                                                                                                 | Pass on all six |
| `superuser-push-analysis-blocks-delete` | Up to 2.42: a dashboard used by a push analysis has the note, a disabled checkbox and delete button, and no **Select all** for it. On 2.43: no note                                                                                                                                                                                  | Pass on all six |
| `tester-non-superuser`                  | A user with `F_PERFORM_MAINTENANCE` sees the notice and only the dashboard shared with them with edit access                                                                                                                                                                                                                         | Pass on all six |
| `viewer-no-authority`                   | A user without the authority sees **Missing authority** and the app starts no integrity run                                                                                                                                                                                                                                          | Pass on all six |
| `*-no-unexpected-errors`                | No console, page or HTTP errors outside the allowlist, for each of the three users                                                                                                                                                                                                                                                   | Pass on all six |

## Screenshots (Sierra Leone, 2.43)

A day value that is not a whole number:

![Invalid day value](screenshots/sl-2.43-05-invalid-days.png)

All six matching test dashboards selected across two pages:

![Selected across pages](screenshots/sl-2.43-06-selected-all-matching.png)

After narrowing the name filter, three remain selected:

![Selection narrowed](screenshots/sl-2.43-07-selection-narrowed.png)
