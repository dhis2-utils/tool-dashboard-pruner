# Dashboard Pruner Tool { #tool-dashboard-pruner }

## What the tool is for { #tool-dashboard-pruner-about }

The Dashboard Pruner Tool finds dashboards that are empty or that nobody has opened for a year, and lets system administrators delete them. It uses the DHIS2 data integrity checks to find the dashboards.

When you delete a dashboard, DHIS2 removes the dashboard and its layout. The visualizations, maps and other items that the dashboard showed stay in DHIS2.

## Before you start { #tool-dashboard-pruner-before-you-start }

> **Warning**
>
> You cannot undo a deletion. Try the tool on a copy of your database before you use it on a production server.

- The tool works with DHIS2 v40 and later.
- You need the **Perform maintenance tasks** authority (`F_PERFORM_MAINTENANCE`), or the `ALL` authority (superuser). The tool runs data integrity checks, and DHIS2 requires one of these authorities for them.
- If you are not a superuser, a user role must also give you the app authority. In the user role editor, it is called **tooldashboardpruner app** (`M_tooldashboardpruner`).
- A superuser sees every dashboard that the check finds. Other users see only the dashboards that they can delete.

The tool counts only _active views_: the times when a user opened the dashboard in the Dashboard app. A dashboard that only opens by itself when a user logs in has no active views.

## Install the tool { #tool-dashboard-pruner-install }

The tool is not on the App Hub. Install it in one of two ways:

- Download the zip file from the [releases of the tool on GitHub](https://github.com/dhis2-utils/tool-dashboard-pruner/releases). In the App Management app, upload the zip file.
- Install it from the DHIS2 Admin Toolbox app.

## Find dashboards to delete { #tool-dashboard-pruner-find }

1. Open the **Dashboard Pruner Tool**. The tool runs the **Dashboards with no items** check, and shows the result in a table.
2. To see the other check, choose **Dashboards not viewed in one year** in **Integrity check**.
3. To run the check again, click **Run check again**. **Checked at** shows when DHIS2 made the result that the table shows.

To open a dashboard in the Dashboard app, click **Open** in its row. This counts as an active view, so the dashboard is not in the **Dashboards not viewed in one year** result the next time the check runs.

## Filter the list { #tool-dashboard-pruner-filter }

The row under the column headers has a filter for each column. Use the filters to show only some of the dashboards:

- **Dashboard**: enter text in **Name contains** to show the dashboards whose name contains the text. Capital letters do not matter.
- **Created (days ago)**, **Last updated (days ago)** and **Last viewed (days ago)**: enter a whole number of days in **At least**. For example, enter `730` under **Last updated (days ago)** to show the dashboards that nobody has changed for two years.
- **Public access**: choose one or more of **Public (can edit)**, **Public (can view)**, **Not public** and **Unknown**.
- **Never viewed only**: show only the dashboards that nobody has opened. This filter and the filter under **Last viewed (days ago)** are only in the **Dashboards not viewed in one year** check.

The tool shows only the dashboards that match all the filters. The line above the table shows how many match, for example **12 of 340 dashboards match**. To show all dashboards again, click **Clear filters**.

A dashboard that nobody has opened counts as the oldest, so it matches every number of days under **Last viewed (days ago)**.

If a filter does not hold a whole number of days, it shows **Enter a whole number of days** and the table shows no dashboards.

![The filter row with 730 under Last updated and Not public chosen under Public access](resources/images/tool-dashboard-pruner/filters.png)

## Delete dashboards { #tool-dashboard-pruner-delete }

> **Warning**
>
> You cannot undo a deletion. Check the list in the confirmation window before you click **Delete**.

To delete one dashboard, click **Delete** in its row, then click **Delete** in the confirmation window.

To delete many dashboards at a time:

1. Use the filters to show the dashboards that you want to delete.
2. Click **Select all _n_ matching** to choose every dashboard that matches the filters, on all pages of the table. The checkbox in the column header chooses the dashboards on the current page only.
3. Click **Delete selected**. A window lists the dashboards that the tool will delete.
4. Click **Delete**. A message shows how many dashboards DHIS2 deleted, and the check runs again.

The tool deletes only the selected dashboards that match the filters. When you change a filter, the tool clears the selection of every dashboard that no longer matches.

If DHIS2 cannot delete a dashboard, the message says why, and the dashboard stays selected so that you can try again.

![All 151 dashboards that match the filters selected, on all pages of the table](resources/images/tool-dashboard-pruner/selection.png)

## Known limitations { #tool-dashboard-pruner-limitations }

- In DHIS2 v42 and earlier, you cannot delete a dashboard that a push analysis uses. The tool shows the name of the push analysis, and you cannot choose the dashboard. Delete the push analysis first. DHIS2 v43 has no push analysis.
- DHIS2 keeps the result of an integrity check for up to one hour. **Checked at** shows when the result was made. Click **Run check again** to get a new result.
- The tool does not keep the filters when you change the check or open the tool again.
- The ages in days come from the dates that the server stores, without a time zone. Near midnight, an age can be one day different from what you expect.
- The tool does not show who created a dashboard or how many users it is shared with.
