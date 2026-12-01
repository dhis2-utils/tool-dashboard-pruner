> [!WARNING]
> The suite creates and deletes dashboards, users and user roles, and installs and uninstalls the app. Run it only against a throwaway DHIS2 instance that you can reset or recreate. Never run it against a production server, a shared test server or a play server.

# End-to-end tests

Playwright acceptance suite for the Dashboard Pruner Tool. It installs the built app on a DHIS2 instance, seeds its own test dashboards and users, runs the flows in the app, cleans up and uninstalls the app.

The suite follows contract version 1 of `e2e/run.sh` in [reference-tool-conventions](https://github.com/dhis2-utils/reference-tool-conventions/blob/main/TESTING.md).

## Requirements

- Python 3 with Playwright for Python: `pip install playwright && playwright install chromium`.
- A throwaway DHIS2 instance, 2.40 or later, with an organisation unit hierarchy. The Sierra Leone demo database works. To get a local instance, see [DHIS2 in Docker](https://developers.dhis2.org/docs/tutorials/dhis2-docker/).
- A user with the `ALL` authority on that instance.
- The built app: run `pnpm build` in the repo root.

## Run the suite

```bash
mkdir -p /tmp/pruner-e2e
DHIS2_URL=http://localhost:8080 DHIS2_USER=admin DHIS2_PASS=district \
RESULTS_DIR=/tmp/pruner-e2e APP_ZIP=$PWD/build/bundle/tool-dashboard-pruner-1.1.0.zip \
  e2e/run.sh
```

| Variable                   | Required | Meaning                                                             |
| -------------------------- | -------- | ------------------------------------------------------------------- |
| `DHIS2_URL`                | yes      | Instance base URL, no trailing slash                                |
| `DHIS2_USER`, `DHIS2_PASS` | yes      | A user with the `ALL` authority. No default.                        |
| `APP_ZIP`                  | yes      | Absolute path of the built bundle                                   |
| `RESULTS_DIR`              | yes      | Existing directory for `results.json` and screenshots               |
| `LABEL`                    | no       | Label for output and screenshot names. Default: the server version. |
| `APP_KEY`                  | no       | Default: the key the server gives the installed app                 |

The exit code is 0 when every test passed, 1 when a test failed, and 2 when the suite could not run. `results.json` has one entry per test, with a stable `id`.

## What it creates and deletes

Every object it creates has a name that starts with `E2E tool-dashboard-pruner` and the time of the run:

- seven empty dashboards, four of them owned by a test user and shared with nobody;
- a push analysis on one of them, on DHIS2 2.42 and earlier;
- two user roles and two users (`e2e_pruner_tester_…` can run integrity checks, `e2e_pruner_viewer_…` cannot).

Before it creates an object, the suite records it in the dataStore at `e2e-state/tool-dashboard-pruner`. At the start and the end of every run it deletes what that record lists, so a run that was stopped is cleaned up by the next one. It also deletes the integrity check jobs the test users started, because DHIS2 does not delete a user that such a job refers to.

The flows also delete five of the seeded dashboards through the app. They do not change any other data.

## Files

- `run.sh` checks the variables and starts `run.py`.
- `run.py` installs the app, seeds, runs the flows, cleans up and writes `results.json`.
- `seed.py` creates the test objects and deletes them again.
- `test_pruner.py` has the flows.
- `dhis2api.py` is a small Web API client.
