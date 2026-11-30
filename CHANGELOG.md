# Changelog

All notable changes to this project will be documented in this file.

## [1.1.0] - 2026-11-30

### Upgrading

- The app key changes from `Dashboard-Pruner-Tool` to `tool-dashboard-pruner`, so DHIS2 installs this version as a new app next to the old one. Install it, then uninstall the old Dashboard Pruner Tool in the App Management app, or two entries remain in the menu.
- Add the new app's authority (`M_tooldashboardpruner`, shown as "tooldashboardpruner app") to every user role that gave access to the old app (`M_DashboardPrunerTool`). Until then, users without the `ALL` authority cannot open it.
- Bookmarks to the old app URL stop working.

### Added

- A filter row under the column headers, with a filter for every column: name contains, created, last updated and last viewed ("at least" a number of days ago), public access, and "never viewed only". The bar above the table shows how many dashboards match.
- "Select all N matching" selects every dashboard that matches the filters, on all pages, and "Clear selection" clears it. The checkbox in the column header now selects the current page only.
- User documentation in `docs/user/`.

### Changed

- Maturity raised from Experimental to Validated.
- Changing a filter, or a new check result, deselects the dashboards that are no longer listed, instead of clearing the whole selection. Only selected dashboards that are listed and match the filters are deleted.
- The search box is replaced by the "Name contains" filter.
- The author shown in App Management is "HISP Centre - University of Oslo".
- Linting and formatting use Ultracite (Oxlint and Oxfmt) over the DHIS2 house style, and CI runs a separate typecheck.
- The end-to-end suite follows the `e2e/run.sh` contract of reference-tool-conventions: it installs the app, names its test objects per run, records them in the dataStore and removes them afterwards.

## [1.0.0]

### Changed

- Rebuilt on the DHIS2 App Platform (React, `@dhis2/ui`, `@dhis2/app-runtime`), replacing the
  webpack/jQuery/DataTables implementation. The app key is unchanged, so installing this version
  upgrades 0.1.x in place.
- One selection checkbox per row plus a select-all checkbox (which selects only the rows matching the
  current search) replace the separate "Delete selected" / "Delete all empty dashboards" buttons.
- Deletions are confirmed in a dialog that lists the dashboards to be deleted.
- The "Share with me" button and the automatic sharing of each dashboard before deleting it were
  removed: superusers can already read and delete every dashboard, and other users are only shown
  dashboards they can delete. Each row has an **Open** link to the dashboard instead.
- Requires DHIS2 2.40 or newer.

### Added

- Dashboards that a push analysis uses (up to DHIS2 2.42) are marked and cannot be selected or deleted,
  since the server refuses to delete them. If a delete still fails for that reason, the message says so
  instead of showing the database error.
- "Last viewed (days ago)" column for the "not viewed in one year" check, showing "Never" for
  dashboards that were never opened.
- "Run check again" button and the time the shown results were computed.
- Public access shows whether the public can view or edit a dashboard.
- Translatable user interface.

### Fixed

- Deleted dashboards no longer reappear in the list after deleting. The server keeps the previous
  integrity check result for up to an hour and keeps serving it while a new run is in progress; the
  app now waits for the result of the run it started.
- Dashboards that are public with view-only access were shown as "Private".
- The "last updated" column showed the last viewed date for the "not viewed in one year" check.
- On DHIS2 2.40 and 2.41, dashboards not shared with the superuser showed "Unknown" for created date and
  public access. They are now looked up individually.
- Dashboard names are no longer inserted into the page as HTML (stored cross-site scripting).

## [0.1.1]

### Added

- Include DHIS2 header bar

### Fixed

- Fixed webpack config to properly load project

## [0.1.0]

### Added

- Initial release.
- Updated automation to release zip artifact.
