"""Acceptance flows for the Dashboard Pruner app (Playwright for Python).

run.py installs the app, seeds, calls run_all() and cleans up. Each flow
returns a short message on success and raises on failure; its id (the
function name without `flow_`) is stable from run to run.
"""

import os
import re
import time
from datetime import datetime

from playwright.sync_api import sync_playwright

import dhis2api as api

CHECK_NO_ITEMS = "dashboards_no_items"
CHECK_NOT_VIEWED = "dashboards_not_viewed_one_year"
CHECK_TIMEOUT_MS = int(os.environ.get("CHECK_TIMEOUT_MS", "240000"))
DAY_S = 24 * 60 * 60

SEL_CHECK_SELECT = "[data-test='check-select']"
SEL_SELECT_INPUT = "[data-test='dhis2-uicore-select-input']"
SEL_TABLE = "[data-test='dashboard-table']"
SEL_ROW = "[data-test='dashboard-row']"
SEL_EMPTY = "[data-test='empty-state']"
SEL_PAGINATION = "[data-test='dhis2-uiwidgets-pagination-summary']"
SEL_PAGE_SIZE = "[data-test='dhis2-uiwidgets-pagination-pagesize-select']"
SEL_PAGE_NEXT = "[data-test='dhis2-uiwidgets-pagination-page-next']"
SEL_OPTION = "[data-test='dhis2-uicore-singleselectoption']"
SEL_MULTI_OPTION = "[data-test='dhis2-uicore-multiselectoption']"
SEL_ALERT = "[data-test='dhis2-uicore-alertbar']"
SEL_SELECT_ALL = "[data-test='select-all'] input"
SEL_SELECT_MATCHING = "[data-test='select-all-matching']"
SEL_CLEAR_SELECTION = "[data-test='clear-selection']"
SEL_MATCH_COUNT = "[data-test='match-count']"
SEL_DELETE_SELECTED = "[data-test='delete-selected']"
SEL_DELETE_ROW = "[data-test='delete-row']"
SEL_CONFIRM = "[data-test='confirm-delete']"
SEL_MODAL = "[data-test='delete-modal']"
SEL_HEADERS = f"{SEL_TABLE} thead th"
SEL_SELECT_ROW = "[data-test='select-row'] input"
SEL_PUSH_NOTE = "[data-test='push-analysis-note']"
SEL_FILTER_NAME = "[data-test='filter-name'] input"
SEL_FILTER_ACCESS = "[data-test='filter-public-access']"
SEL_NEVER_VIEWED = "[data-test='filter-never-viewed'] input"
SEL_CLEAR_FILTERS = "[data-test='clear-filters']"
SEL_FILTER_ROW = "[data-test='filter-row']"
# Platform noise that is not caused by the app
IGNORED_ERRORS = ("not a secure context", "logo_banner", "Failed to load resource")
# Up to 2.41 the app looks up dashboards by id; 404 means "deleted since the
# check ran" and is handled
EXPECTED_404 = re.compile(r"^404 .*/api/\d+/dashboards/[A-Za-z0-9]{11}\?fields=")


def days_since(timestamp, now):
    """Whole days since a server timestamp, as the app computes them."""
    if not timestamp:
        return None
    then = datetime.fromisoformat(timestamp.replace(" ", "T"))
    return max(0, int((now - then).total_seconds() // DAY_S))


def median(values):
    ordered = sorted(values)
    return ordered[len(ordered) // 2]


class Session:
    """One logged-in browser context with captured errors."""

    def __init__(self, browser, ctx, user, password):
        self.ctx = ctx
        self.context = browser.new_context(viewport={"width": 1400, "height": 1000})
        self.events = {"console_errors": [], "page_errors": [], "http_errors": []}
        self.integrity_posts = 0
        self.page = self.context.new_page()
        self.page.on("console", self._on_console)
        self.page.on("pageerror", lambda e: self.events["page_errors"].append(str(e)))
        self.page.on("response", self._on_response)
        self.page.on("request", self._on_request)
        self.root = self._open(user, password)

    def _on_console(self, msg):
        if msg.type == "error":
            self.events["console_errors"].append(msg.text)

    def _on_request(self, req):
        if req.method == "POST" and "/dataIntegrity" in req.url:
            self.integrity_posts += 1

    def _on_response(self, resp):
        if resp.status >= 400:
            self.events["http_errors"].append(f"{resp.status} {resp.url}")

    def unexpected_errors(self):
        errors = self.events["page_errors"] + self.events["console_errors"]
        errors += self.events["http_errors"]
        return [
            e for e in errors if not any(n in e for n in IGNORED_ERRORS) and not EXPECTED_404.match(e)
        ]

    def _open(self, user, password):
        name, value = api.session_cookie(user, password)
        host = re.sub(r"^https?://", "", api.BASE_URL).split(":")[0].split("/")[0]
        self.context.add_cookies([{"name": name, "value": value, "domain": host, "path": "/"}])
        self.page.goto(f"{api.BASE_URL}/api/apps/{self.ctx['app_key']}/index.html")
        return self._find_app_frame()

    def _find_app_frame(self, timeout_s=120):
        # 2.42+ serves installed apps inside the global-shell iframe
        deadline = time.time() + timeout_s
        while time.time() < deadline:
            for frame in self.page.frames:
                try:
                    if frame.locator("h1", has_text="Dashboard pruner").count():
                        return frame
                except Exception:  # frame detached while navigating
                    continue
            time.sleep(0.5)
        raise TimeoutError("App did not render")

    # Navigation and waiting

    def goto_check(self, code):
        # The selected check lives in the hash route (?check=...)
        self.root.evaluate(f"() => {{ window.location.hash = '#/?check={code}' }}")
        self.wait_for_check(code)

    def wait_for_check(self, code):
        # Only the not-viewed table has a "Last viewed" column; wait for the
        # table of this check before waiting for its results
        last_viewed = self.root.locator(SEL_HEADERS, has_text="Last viewed")
        deadline = time.time() + CHECK_TIMEOUT_MS / 1000
        while time.time() < deadline:
            table = self.root.locator(SEL_TABLE).count() > 0
            if table and (last_viewed.count() > 0) == (code == CHECK_NOT_VIEWED):
                break
            time.sleep(0.25)
        self.wait_for_results()

    def wait_for_results(self):
        # Rows may first show a cached result while the check reruns
        self.root.locator(f"{SEL_ROW}, {SEL_EMPTY}").first.wait_for(timeout=CHECK_TIMEOUT_MS)
        self.root.locator("output").wait_for(state="detached", timeout=CHECK_TIMEOUT_MS)

    # Reading the table

    def total(self):
        """Rows matching the filters, from the pagination footer."""
        if self.root.locator(SEL_EMPTY).count():
            return 0
        text = self.root.locator(SEL_PAGINATION).inner_text()
        return int(re.search(r"of (\d+)\s*$", text.strip()).group(1))

    def selected_count(self):
        label = self.root.locator(SEL_DELETE_SELECTED).inner_text()
        found = re.search(r"\((\d+)\)", label)
        return int(found.group(1)) if found else 0

    def headers(self):
        return [h.strip() for h in self.root.locator(SEL_HEADERS).all_inner_texts()]

    # Filters

    def _fill(self, selector, value):
        # Filtering is synchronous client-side; wait until the input holds it
        self.root.locator(selector).fill(value)
        self.root.wait_for_function(
            "([sel, v]) => document.querySelector(sel)?.value === v",
            arg=[selector, value],
        )

    def filter_name(self, text):
        self._fill(SEL_FILTER_NAME, text)

    def filter_days(self, column, value=""):
        self._fill(f"[data-test='filter-{column}'] input", str(value))

    def filter_access(self, labels):
        self.root.locator(SEL_FILTER_ACCESS).locator(SEL_SELECT_INPUT).click()
        for label in labels:
            self.root.locator(SEL_MULTI_OPTION, has_text=label).first.click()
        self.page.keyboard.press("Escape")
        self.root.locator(SEL_MULTI_OPTION).first.wait_for(state="detached")

    def clear_filters(self):
        # The button is only there while a filter is set
        button = self.root.locator(SEL_CLEAR_FILTERS)
        if button.count():
            button.click()

    def set_page_size(self, size):
        self.root.locator(SEL_PAGE_SIZE).locator(SEL_SELECT_INPUT).click()
        self.root.locator(SEL_OPTION, has_text=re.compile(rf"^\s*{size}\s*$")).first.click()

    # Deleting

    def wait_alerts_gone(self):
        # Alerts auto-hide; a lingering one would be mistaken for the next result
        alerts = self.root.locator(SEL_ALERT)
        for i in range(alerts.count()):
            alerts.nth(i).wait_for(state="detached", timeout=30000)

    def alert_text(self):
        alert = self.root.locator(SEL_ALERT).last
        alert.wait_for(timeout=120000)
        return alert.inner_text()

    def confirm_delete(self):
        self.root.locator(SEL_MODAL).wait_for()
        self.wait_alerts_gone()
        listed = self.root.locator(f"{SEL_MODAL} li").all_inner_texts()
        self.root.locator(SEL_CONFIRM).click()
        alert = self.alert_text()
        self.wait_for_results()
        return listed, alert

    def shot(self, name):
        path = os.path.join(self.ctx["results_dir"], f"{self.ctx['label']}-{name}.png")
        self.page.screenshot(path=path, full_page=True)

    def close(self):
        self.context.close()


# Superuser flows. They share one session and run in this order: later flows
# rely on the dashboards that earlier ones deleted.


def flow_default_check(s):
    s.wait_for_results()
    expected = len(api.run_check(CHECK_NO_ITEMS))
    shown = s.total()
    s.shot("01-no-items")
    assert shown == expected, f"table shows {shown}, API reports {expected}"
    assert not any("Last viewed" in h for h in s.headers()), s.headers()
    assert s.root.locator(SEL_FILTER_ROW).count() == 1, "filter row missing"
    return f"{shown} empty dashboards listed (API: {expected})"


def flow_not_viewed_check(s):
    s.root.locator(SEL_CHECK_SELECT).locator(SEL_SELECT_INPUT).click()
    s.root.get_by_text("Dashboards not viewed in one year").last.click()
    s.wait_for_check(CHECK_NOT_VIEWED)
    expected = len(api.run_check(CHECK_NOT_VIEWED))
    shown = s.total()
    s.shot("02-not-viewed")
    assert shown == expected, f"table shows {shown}, API reports {expected}"
    assert any("Last viewed" in h for h in s.headers()), s.headers()
    return f"{shown} stale dashboards listed (API: {expected})"


def flow_filter_name(s):
    prefix = s.ctx["seed"]["prefix"]
    s.goto_check(CHECK_NO_ITEMS)
    s.filter_name(f"{prefix.upper()} PRIVATE")
    private = s.total()
    s.filter_name(f"{prefix} public-view")
    label = s.root.locator(SEL_ROW).first.inner_text()
    s.clear_filters()
    assert private == 4, f"expected 4 private test dashboards, got {private}"
    assert "Public (can view)" in label, label
    return "name filter is case-insensitive (4 rows); 'Public (can view)' shown"


def flow_filter_public_access(s):
    prefix = s.ctx["seed"]["prefix"]
    s.goto_check(CHECK_NO_ITEMS)
    full = s.total()
    s.filter_name(prefix)
    s.filter_access(["Public (can view)"])
    rows = s.root.locator(SEL_ROW).all_inner_texts()
    counts = s.root.locator(SEL_MATCH_COUNT).inner_text()
    s.shot("03-filter-public-access")
    s.clear_filters()
    after_clear = s.total()
    assert len(rows) == 1 and "public-view" in rows[0], rows
    assert re.search(rf"1 of {full} dashboards match", counts), counts
    assert after_clear == full, f"{after_clear} rows after clearing, expected {full}"
    return f"name + public access -> 1 row ('{counts.strip()}'); cleared -> {full}"


def _not_viewed_expectations():
    """Day values per flagged dashboard, read from the API as the app does."""
    now = datetime.now()
    rows = []
    for issue in api.run_check(CHECK_NOT_VIEWED):
        status, dashboard = api.get(f"dashboards/{issue['id']}?fields=created")
        if status == 200:
            rows.append(
                {
                    "created": days_since(dashboard["created"], now),
                    "viewed": days_since(issue.get("comment"), now),
                }
            )
    return rows


def flow_filter_days_match_api(s):
    s.goto_check(CHECK_NOT_VIEWED)
    rows = _not_viewed_expectations()
    created_t = median([r["created"] for r in rows])
    viewed = [r["viewed"] for r in rows if r["viewed"] is not None]
    cases = [("created", created_t, sum(r["created"] >= created_t for r in rows))]
    if viewed:
        viewed_t = median(viewed)
        # Never viewed counts as the oldest, so it matches any number of days
        cases.append(("last-viewed", viewed_t, sum(r["viewed"] is None or r["viewed"] >= viewed_t for r in rows)))
    results = []
    for column, minimum, expected in cases:
        s.filter_days(column, minimum)
        shown = s.total()
        s.filter_days(column)
        results.append(f"{column} >= {minimum}: {shown}/{expected}")
        assert shown == expected, f"{column} >= {minimum}: table {shown}, API {expected}"
    s.root.locator(SEL_NEVER_VIEWED).check()
    never = s.total()
    s.shot("04-never-viewed-only")
    s.root.locator(SEL_NEVER_VIEWED).uncheck()
    expected_never = sum(r["viewed"] is None for r in rows)
    assert never == expected_never, f"never viewed: table {never}, API {expected_never}"
    return "; ".join(results) + f"; never viewed only: {never}/{expected_never}"


def flow_invalid_days(s):
    # A letter o for a zero: must show an error and match nothing, never
    # silently turn the filter off
    s.filter_days("created", "36o")
    message = s.root.locator("[data-test='filter-created'] [aria-live]").inner_text()
    empty = s.root.locator(SEL_EMPTY).inner_text()
    s.shot("05-invalid-days")
    s.filter_days("created")
    assert "whole number" in message, message
    assert "No dashboards match the filters" in empty, empty
    return f"'{message.strip()}'; table empty"


def flow_open_link(s):
    seeded = s.ctx["seed"]["dashboards"]
    s.goto_check(CHECK_NO_ITEMS)
    s.filter_name(f"{s.ctx['seed']['prefix']} shared-edit")
    href = s.root.locator(f"{SEL_ROW} a").first.get_attribute("href")
    resp = s.context.request.get(href)
    s.clear_filters()
    assert href.endswith(f"#/{seeded['shared-edit']}"), href
    assert resp.ok, f"{resp.status} for {href}"
    return f"link {href} -> HTTP {resp.status}"


def flow_single_delete(s):
    seeded = s.ctx["seed"]["dashboards"]
    name = f"{s.ctx['seed']['prefix']} private-1"
    s.goto_check(CHECK_NO_ITEMS)
    s.filter_name(name)
    s.root.locator(SEL_DELETE_ROW).first.click()
    _, alert = s.confirm_delete()
    kept_filter = s.root.locator(SEL_FILTER_NAME).input_value()
    remaining = s.total()
    s.clear_filters()
    assert "1 dashboard deleted" in alert, alert
    assert kept_filter == name, "the filter was reset by the rerun"
    assert not api.dashboard_exists(seeded["private-1"]), "dashboard still exists in API"
    assert remaining == 0, "deleted dashboard reappeared after the check reran"
    return f"alert '{alert.strip()}'; API 404; filter kept; row gone after rerun"


def flow_select_matching_and_delete(s):
    """Select all rows matching a filter across pages, narrow the filter, and
    delete: only the rows matching the narrower filter are deleted."""
    seed = s.ctx["seed"]
    seeded = seed["dashboards"]
    targets = [seeded["private-2"], seeded["private-3"], seeded["private-4"]]
    keep = [seeded["shared-edit"], seeded["public-view"], seeded["push"]]
    s.goto_check(CHECK_NO_ITEMS)
    total_before = s.total()
    s.set_page_size(5)
    s.filter_name(seed["prefix"])
    matching = s.total()
    selectable = matching - (1 if seed["push_analysis"] else 0)
    # The header checkbox selects the current page only
    page_selectable = s.root.locator(f"{SEL_SELECT_ROW}:enabled").count()
    s.root.locator(SEL_SELECT_ALL).check()
    selected_header = s.selected_count()
    s.root.locator(SEL_CLEAR_SELECTION).click()
    # "Select all N matching" selects every page
    s.root.locator(SEL_SELECT_MATCHING).click()
    selected_wide = s.selected_count()
    pages = s.root.locator(SEL_PAGE_NEXT).is_enabled()
    s.shot("06-selected-all-matching")
    s.filter_name(f"{seed['prefix']} private")
    selected_narrow = s.selected_count()
    s.shot("07-selection-narrowed")
    s.root.locator(SEL_DELETE_SELECTED).click()
    listed, alert = s.confirm_delete()
    s.clear_filters()
    total_after = s.total()
    assert matching == 6, f"expected 6 remaining test dashboards, got {matching}"
    assert pages, "expected more than one page at page size 5"
    assert selected_wide == selectable, f"selected {selected_wide} of {selectable} selectable"
    assert selected_header == page_selectable < selectable, (
        f"header checkbox selected {selected_header}; page has {page_selectable}, all pages {selectable}"
    )
    assert selected_narrow == 3, f"narrowing kept {selected_narrow} selected, expected 3"
    assert len(listed) == 3 and all("private" in n for n in listed), listed
    assert "3 dashboards deleted" in alert, alert
    assert not any(api.dashboard_exists(uid) for uid in targets), "a target still exists"
    assert all(api.dashboard_exists(uid) for uid in keep), "a dashboard outside the filter was deleted"
    assert total_after == total_before - 3, f"{total_before} -> {total_after}"
    return (
        f"header selected {selected_header} on the page; button {selected_wide} across pages; narrowed to {selected_narrow}; "
        f"'{alert.strip()}'; {total_before} -> {total_after} rows"
    )


def flow_delete_then_switch_check(s):
    # Both checks list empty never-viewed dashboards; deleting under one check
    # must not leave the row in the other check's cached result
    uid = s.ctx["seed"]["dashboards"]["public-view"]
    name = f"{s.ctx['seed']['prefix']} public-view"
    s.goto_check(CHECK_NOT_VIEWED)
    s.goto_check(CHECK_NO_ITEMS)
    s.filter_name(name)
    s.root.locator(SEL_DELETE_ROW).first.click()
    s.confirm_delete()
    s.goto_check(CHECK_NOT_VIEWED)
    s.filter_name(name)
    remaining = s.total()
    s.clear_filters()
    assert not api.dashboard_exists(uid), "dashboard still exists in API"
    assert remaining == 0, "deleted dashboard still listed by the other check"
    return "deleted under one check; not listed when switching to the other"


def flow_push_analysis_blocks_delete(s):
    seed = s.ctx["seed"]
    s.goto_check(CHECK_NO_ITEMS)
    s.filter_name(f"{seed['prefix']} push")
    row = s.root.locator(SEL_ROW).first
    note = row.locator(SEL_PUSH_NOTE)
    if not seed["push_analysis"]:
        has_note = note.count() > 0
        s.clear_filters()
        assert not has_note, "push-analysis note shown on a version without push analysis"
        return "no push analysis on this version: row is deletable"
    text = note.inner_text()
    checkbox_disabled = row.locator(SEL_SELECT_ROW).is_disabled()
    delete_disabled = row.locator(SEL_DELETE_ROW).is_disabled()
    select_matching = s.root.locator(SEL_SELECT_MATCHING).count()
    s.shot("08-push-analysis-blocked")
    s.clear_filters()
    assert f"{seed['prefix']} push analysis" in text, text
    assert checkbox_disabled and delete_disabled, "blocked row can still be deleted"
    assert select_matching == 0, "'Select all matching' offered for a row that cannot be selected"
    assert api.dashboard_exists(seed["dashboards"]["push"])
    return f"note '{text.strip()}'; checkbox, delete and select-all disabled"


def flow_non_superuser(s):
    s.wait_for_results()
    notice = s.root.get_by_text("Limited to dashboards you can delete").count()
    shown = s.total()
    rows = s.root.locator(SEL_ROW).all_inner_texts()
    s.shot("09-non-superuser")
    assert notice, "non-superuser notice missing"
    assert shown == len(s.ctx["seed"]["tester_deletable"]), f"{shown} rows: {rows}"
    assert all("shared-edit" in r for r in rows), rows
    return f"notice shown; {shown} row(s): only the dashboard shared with edit access"


def flow_no_authority(s):
    s.root.get_by_text("Missing authority").wait_for(timeout=30000)
    s.shot("10-no-authority")
    assert s.integrity_posts == 0, f"{s.integrity_posts} integrity runs started"
    return "'Missing authority' warning shown instead of running the check"


SUPERUSER_FLOWS = [
    flow_default_check,
    flow_not_viewed_check,
    flow_filter_name,
    flow_filter_public_access,
    flow_filter_days_match_api,
    flow_invalid_days,
    flow_open_link,
    flow_single_delete,
    flow_select_matching_and_delete,
    flow_delete_then_switch_check,
    flow_push_analysis_blocks_delete,
]


def _test_id(role, flow):
    return f"{role}-" + flow.__name__.removeprefix("flow_").replace("_", "-")


def run_flows(browser, ctx, login, flows, tests):
    role, user, password = login
    try:
        session = Session(browser, ctx, user, password)
    except Exception as err:
        for flow in flows:
            tests.append({"id": _test_id(role, flow), "status": "fail", "message": f"app did not open: {err}"})
        return
    try:
        for flow in flows:
            entry = {"id": _test_id(role, flow)}
            try:
                entry.update(status="pass", message=flow(session))
            except Exception as err:  # record and go on with the next flow
                entry.update(status="fail", message=f"{type(err).__name__}: {err}")
                session.shot(f"fail-{entry['id']}")
            tests.append(entry)
            print(f"{entry['status']:4} {entry['id']}: {entry['message']}", flush=True)
        unexpected = session.unexpected_errors()
        tests.append(
            {
                "id": f"{role}-no-unexpected-errors",
                "status": "fail" if unexpected else "pass",
                "message": "; ".join(e[:200] for e in unexpected) or "none",
            }
        )
    finally:
        session.close()


def run_all(ctx):
    """Run every flow; return the list of test results."""
    users = ctx["seed"]["users"]
    tests = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--disable-dev-shm-usage"])
        try:
            run_flows(browser, ctx, ("superuser", api.USER, api.PASSWORD), SUPERUSER_FLOWS, tests)
            run_flows(browser, ctx, ("tester", users["tester"], users["password"]), [flow_non_superuser], tests)
            run_flows(browser, ctx, ("viewer", users["viewer"], users["password"]), [flow_no_authority], tests)
        finally:
            browser.close()
    return tests
