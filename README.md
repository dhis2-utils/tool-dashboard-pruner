# Dashboard Pruner Tool

> ![Maturity: Experimental](https://img.shields.io/badge/maturity-Experimental-orange)  
> Intended use: find and delete dashboards that are empty or have not been viewed in a year.  
> Maintainers: HISP Centre implementation team.

> [!WARNING]
> This tool is for system administrators. It deletes dashboards, and a deletion cannot be undone. It has not been through the testing that the core DHIS2 apps get. Try it on a copy of your database first.

The Dashboard Pruner Tool runs the DHIS2 data integrity checks for empty and unviewed dashboards, lets you filter the result on every column, and deletes the dashboards you select. The user documentation is in [`docs/user/`](docs/user/tool-dashboard-pruner.md).

## Supported DHIS2 versions

DHIS2 2.40 and later (`minDHIS2Version` in `d2.config.js`). Release 1.1.0 was tested on 2.41, 2.42 and 2.43 with the Sierra Leone and Lao HMIS demo databases.

## Prerequisites

- Node.js 22 and pnpm 10 (the version is pinned in `packageManager` in `package.json`).
- A DHIS2 instance to run against, 2.40 or later, with a user that has the `ALL` or `F_PERFORM_MAINTENANCE` authority. For a local instance, see [DHIS2 in Docker](https://developers.dhis2.org/docs/tutorials/dhis2-docker/).

## Install the dependencies

```bash
pnpm install
```

## Start the tool against a local instance

```bash
pnpm start --proxy http://localhost:8080
```

Open http://localhost:3000 and log in with `http://localhost:8080` as the server, which is the proxy. Without `--proxy`, the development server expects DHIS2 on http://localhost:8080 and the instance must allow http://localhost:3000 in its CORS allowlist.

## Test, lint and build

```bash
pnpm test                  # unit tests (Jest, next to the code as *.test.ts)
pnpm run lint              # Ultracite: Oxlint and Oxfmt over the DHIS2 house style
pnpm exec tsc --noEmit     # typecheck
pnpm run build             # creates build/bundle/tool-dashboard-pruner-<version>.zip
```

`pnpm run fix` applies the safe lint fixes, and `pnpm run format` formats the code. The lint setup follows [LINTING.md](https://github.com/dhis2-utils/reference-tool-conventions/blob/main/LINTING.md) in reference-tool-conventions; `AGENTS.md` has the rules for AI agents.

The end-to-end suite in [`e2e/`](e2e/README.md) installs the built app on a throwaway DHIS2 instance and tests it in a browser. It deletes data: read its README first.

## Release

Releases follow [RELEASE-WORKFLOW.md](https://github.com/dhis2-utils/reference-tool-conventions/blob/main/RELEASE-WORKFLOW.md) in reference-tool-conventions:

1. Bump `version` in `package.json`.
2. Add a `## [x.y.z] - YYYY-MM-DD` section at the top of `CHANGELOG.md`.
3. Merge to `main` and let CI pass.
4. Tag the merged commit with `vx.y.z` and push the tag. The release workflow builds the zip and attaches it to a GitHub release.

## Licence

© Copyright University of Oslo 2004-2026. Licensed under BSD-3-Clause. See [LICENSE](LICENSE).
