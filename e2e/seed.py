"""Seed and clean up the test dashboards, users and roles for the e2e suite.

Every object gets a run-unique name, and is recorded in the dataStore at
e2e-state/tool-dashboard-pruner before it is created (TESTING.md, "Seeding and
cleanup" in dhis2-utils/reference-tool-conventions). cleanup() deletes what the
record lists, so a run that was killed is cleaned up by the next one.
"""

import time

import dhis2api as api

REPO = "tool-dashboard-pruner"
STATE_PATH = f"dataStore/e2e-state/{REPO}"
NAME_PREFIX = f"E2E {REPO}"
TEST_PASSWORD = "E2e-Pruner-1234"
CHECK_NO_ITEMS = "dashboards_no_items"
# Push analysis (which blocks deleting its dashboard) was removed in 2.43
PUSH_ANALYSIS_REMOVED_IN = 43
# Deleted in this order: what refers to an object goes before it
CLEANUP_ORDER = ["pushAnalysis", "dashboards", "users", "userRoles"]

# name suffix -> (owner, public sharing, access granted to the tester)
# The private dashboards belong to the viewer and are shared with nobody, so
# the superuser running the app has no sharing-based access to them.
VIEWER = "viewer"
DASHBOARDS = {
    "private-1": (VIEWER, "--------", None),
    "private-2": (VIEWER, "--------", None),
    "private-3": (VIEWER, "--------", None),
    "private-4": (VIEWER, "--------", None),
    "shared-edit": (None, "--------", "rw------"),
    "public-view": (None, "r-------", None),
    # Up to 2.42 this one also gets a push analysis, which blocks deleting it
    "push": (None, "--------", None),
}


class Record:
    """The dataStore record of what this run created (type and UID)."""

    def __init__(self, run_id):
        self.state = {"run": run_id, "objects": []}
        status, body = api.post(STATE_PATH, self.state)
        if status not in (200, 201):
            raise RuntimeError(f"Could not create the e2e record: {status} {body}")

    def add(self, kind, uid):
        # Written before the object is created, so a killed run leaves no
        # object that the record does not list
        self.state["objects"].append({"type": kind, "id": uid})
        status, body = api.put(STATE_PATH, self.state)
        if status not in (200, 201):
            raise RuntimeError(f"Could not update the e2e record: {status} {body}")
        return uid


def _delete_jobs_of(user_ids):
    """Each integrity run the app starts leaves a once-off job configuration
    that refers to the user who started it, and blocks deleting that user."""
    if not user_ids:
        return []
    _, body = api.get(
        "jobConfigurations?fields=id&paging=false" f"&filter=lastUpdatedBy.id:in:[{','.join(user_ids)}]"
    )
    problems = []
    for job in (body or {}).get("jobConfigurations", []):
        code, response = api.delete(f"jobConfigurations/{job['id']}")
        if code not in (200, 204, 404):
            problems.append(f"jobConfigurations/{job['id']}: {code} {response}")
    return problems


def cleanup():
    """Delete everything the record lists, then the record. Returns problems."""
    status, state = api.get(STATE_PATH)
    if status == 404:
        return []
    objects = (state or {}).get("objects", [])
    problems = _delete_jobs_of([o["id"] for o in objects if o["type"] == "users"])
    for kind in CLEANUP_ORDER:
        for obj in (o for o in objects if o["type"] == kind):
            code, body = api.delete(f"{kind}/{obj['id']}")
            if code not in (200, 204, 404):
                problems.append(f"{kind}/{obj['id']}: {code} {body}")
    if problems:
        # Keep the record, so the next run tries again
        return problems
    api.delete(STATE_PATH)
    return []


def _create(path, payload, **auth):
    status, body = api.post(path, payload, **auth)
    if status not in (200, 201):
        raise RuntimeError(f"POST {path} failed: {status} {body}")


def _app_authority(app_key):
    """The authority that opens the app: M_ plus the key without punctuation."""
    _, body = api.get("authorities")
    wanted = "M_" + "".join(c for c in app_key if c.isalnum())
    ids = [a["id"] for a in body["systemAuthorities"]]
    if wanted not in ids:
        raise RuntimeError(f"App authority {wanted} not found")
    return wanted


def _create_role(record, name, authorities):
    uid = record.add("userRoles", api.new_uid())
    _create("userRoles", {"id": uid, "name": name, "authorities": authorities})
    return uid


def _create_user(record, username, role_id, root_ou):
    uid = record.add("users", api.new_uid())
    _create(
        "users",
        {
            "id": uid,
            "firstName": "E2E",
            "surname": username,
            "username": username,
            "password": TEST_PASSWORD,
            "userRoles": [{"id": role_id}],
            "organisationUnits": [{"id": root_ou}],
        },
    )
    return uid


def _create_dashboard(record, name, owner, public, tester):
    auth = {"user": owner, "password": TEST_PASSWORD} if owner else {}
    uid = record.add("dashboards", api.new_uid())
    _create("dashboards", {"id": uid, "name": name}, **auth)
    _, sharing = api.get(f"sharing?type=dashboard&id={uid}", **auth)
    obj = sharing["object"]
    obj["publicAccess"] = public
    obj["userAccesses"] = [{"id": tester[0], "access": tester[1]}] if tester[1] else []
    obj["userGroupAccesses"] = []
    status, body = api.post(f"sharing?type=dashboard&id={uid}", {"object": obj}, **auth)
    if status != 200:
        raise RuntimeError(f"Sharing {name} failed: {status} {body}")
    return uid


def seed(app_key):
    """Create this run's objects; return the state the tests check against."""
    run_id = time.strftime("%Y%m%dT%H%M%S")
    prefix = f"{NAME_PREFIX} {run_id}"
    user_suffix = run_id.lower()
    record = Record(run_id)
    authority = _app_authority(app_key)
    _, roots = api.get("organisationUnits?fields=id&filter=level:eq:1")
    root_ou = roots["organisationUnits"][0]["id"]

    tester_role = _create_role(
        record,
        f"{prefix} tester",
        ["F_PERFORM_MAINTENANCE", "F_DASHBOARD_PUBLIC_ADD", authority],
    )
    viewer_role = _create_role(record, f"{prefix} viewer", ["F_DASHBOARD_PUBLIC_ADD", authority])
    users = {"tester": f"e2e_pruner_tester_{user_suffix}", VIEWER: f"e2e_pruner_viewer_{user_suffix}"}
    tester_id = _create_user(record, users["tester"], tester_role, root_ou)
    _create_user(record, users[VIEWER], viewer_role, root_ou)

    dashboards = {
        suffix: _create_dashboard(
            record,
            f"{prefix} {suffix}",
            users[owner] if owner else None,
            public,
            (tester_id, access),
        )
        for suffix, (owner, public, access) in DASHBOARDS.items()
    }
    push_analysis = api.server_minor() < PUSH_ANALYSIS_REMOVED_IN
    if push_analysis:
        uid = record.add("pushAnalysis", api.new_uid())
        name = f"{prefix} push analysis"
        _create(
            "pushAnalysis",
            {
                "id": uid,
                "name": name,
                "title": name,
                "dashboard": {"id": dashboards["push"]},
                "recipientUserGroups": [],
            },
        )

    # Expectations come from what the server reports after seeding
    _, tester_view = api.get(
        "dashboards?fields=id,access[delete]&paging=false" f"&filter=name:like:{prefix}",
        user=users["tester"],
        password=TEST_PASSWORD,
    )
    flagged = {issue["id"] for issue in api.run_check(CHECK_NO_ITEMS)}
    missing = [s for s, uid in dashboards.items() if uid not in flagged]
    if missing:
        raise RuntimeError(f"Seeded dashboards not flagged as empty: {missing}")
    return {
        "prefix": prefix,
        "dashboards": dashboards,
        "tester_deletable": sorted(d["id"] for d in tester_view["dashboards"] if d["access"]["delete"]),
        "push_analysis": push_analysis,
        "users": {**users, "password": TEST_PASSWORD},
    }
