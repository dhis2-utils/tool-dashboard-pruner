"""Entry point behind e2e/run.sh: install, seed, test, clean up, report.

Writes $RESULTS_DIR/results.json in the shape of contract version 1 (TESTING.md
in dhis2-utils/reference-tool-conventions). Exit code: 0 all passed, 1 a test
failed, 2 the suite could not run.
"""

import json
import os
import sys
import time
import zipfile

import dhis2api as api
import seed

CONTRACT_VERSION = 1


def manifest(zip_path):
    with zipfile.ZipFile(zip_path) as archive:
        return json.loads(archive.read("manifest.webapp"))


def install(zip_path, app_name):
    """Install the zip; return the key the server gave the app."""
    status = api.upload_app(zip_path)
    if not 200 <= status < 300:
        raise RuntimeError(f"App install answered {status}")
    # The app list fills in shortly after an install
    deadline = time.time() + 120
    while time.time() < deadline:
        _, apps = api.get("apps")
        for app in apps or []:
            if app.get("name") == app_name:
                return app["key"]
        time.sleep(2)
    raise RuntimeError(f"Installed app '{app_name}' not found in /api/apps")


def write_results(path, results):
    with open(path, "w") as handle:
        json.dump(results, handle, indent=2)


def main():
    zip_path = os.environ["APP_ZIP"]
    results_dir = os.environ["RESULTS_DIR"]
    started = time.time()
    app = manifest(zip_path)
    server_version = api.server_version()
    label = os.environ.get("LABEL") or server_version
    results = {
        "contract_version": CONTRACT_VERSION,
        "label": label,
        "server_version": server_version,
        "app_key": os.environ.get("APP_KEY", ""),
        "app_version": app["version"],
        "duration_s": 0,
        "total": 0,
        "passed": 0,
        "failed": 0,
        "skipped": 0,
        "tests": [],
    }
    results_file = os.path.join(results_dir, "results.json")
    stage = "cleanup of an earlier run"
    tests = []
    try:
        leftovers = seed.cleanup()
        if leftovers:
            raise RuntimeError("; ".join(leftovers))
        stage = "install"
        key = install(zip_path, app["name"])
        results["app_key"] = os.environ.get("APP_KEY") or key
        stage = "seeding"
        state = seed.seed(results["app_key"])
        stage = "tests"
        from test_pruner import run_all  # imports Playwright

        tests = run_all(
            {"app_key": results["app_key"], "seed": state, "results_dir": results_dir, "label": label}
        )
    except Exception as err:
        results["error"] = f"{stage}: {type(err).__name__}: {err}"
        print(results["error"], file=sys.stderr)
    finally:
        problems = seed.cleanup()
        if results["app_key"]:
            api.delete(f"apps/{results['app_key']}")
        if problems and "error" not in results:
            results["error"] = "cleanup: " + "; ".join(problems)

    results["tests"] = tests if "error" not in results or stage == "tests" else []
    for status in ("pass", "fail", "skip"):
        count = sum(t["status"] == status for t in results["tests"])
        results[{"pass": "passed", "fail": "failed", "skip": "skipped"}[status]] = count
    results["total"] = len(results["tests"])
    results["duration_s"] = round(time.time() - started)
    write_results(results_file, results)
    print(f"{results['passed']} passed, {results['failed']} failed; {results_file}")
    if "error" in results:
        return 2
    return 1 if results["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
