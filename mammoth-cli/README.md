# mammoth-cli

Use [Mammoth Analytics](https://mammoth.io) from a terminal. The `mammoth`
command covers data import and export, transformations, project organization,
automation, and administration. Its interface is readable at a
shell and predictable in scripts and agent runs.

[![PyPI](https://img.shields.io/pypi/v/mammoth-cli)](https://pypi.org/project/mammoth-cli/)
[![Python](https://img.shields.io/pypi/pyversions/mammoth-cli)](https://pypi.org/project/mammoth-cli/)
[![License](https://img.shields.io/pypi/l/mammoth-cli)](https://github.com/EdgeMetric/mammothsdk/blob/main/mammoth-cli/LICENSE)

![Mammoth CLI demo adding a Revenue column and exporting a sales CSV](https://raw.githubusercontent.com/EdgeMetric/mammothsdk/287f775176c841e94e478dd06e85bf56442753c5/docs/assets/cli-live-terminal.gif)

*Recorded on Mammoth production.* [Open CLI GIF](https://raw.githubusercontent.com/EdgeMetric/mammothsdk/287f775176c841e94e478dd06e85bf56442753c5/docs/assets/cli-live-terminal.gif) · [Run the CLI demo](https://github.com/EdgeMetric/mammothsdk/blob/3b9823185f6d7d73d1cf1c35815ec638d00bb265/docs/revenue-demo.md#cli).

[Install](#install) · [Preview a view](#preview-a-view) · [Agent playbook](#give-your-coding-agent-the-cli-playbook) · [Documentation](#documentation)

The CLI prints tables in a terminal and returns structured JSON when piped.
Use `mammoth schema find` to discover commands and `mammoth schema get` to
inspect their inputs.

## Install

```bash
curl -fsSL https://raw.githubusercontent.com/EdgeMetric/mammothsdk/main/mammoth-cli/installers/mammoth-install.sh | bash
mammoth --version
```

Open a new shell if the command isn't on your PATH. The installer also sets
up the bundled agent skill. See [installation options](https://github.com/EdgeMetric/mammothsdk/blob/main/mammoth-cli/docs/installation.md)
for pinned versions.

## Preview a view

Check your profile and endpoint with `mammoth auth status`. Run
`mammoth auth login` in your terminal if the profile needs credentials, then
run `mammoth doctor` to verify access.

```bash
mammoth project list
mammoth dataset list --project 42
mammoth view list 456 --project 42
mammoth view preview 1039 456 --project 42 --input '{"rows": 2}'
```

Replace `42`, `456`, and `1039` with the project, dataset, and view IDs
from the preceding commands.

## Give your coding agent the CLI playbook

Copy the [agent prompt](https://github.com/EdgeMetric/mammothsdk/blob/main/mammoth-cli/docs/agent-prompt.md) into your agent. It covers
installation, login handoff, command discovery, and how to verify results.
Run `mammoth skill show` to read the bundled skill.

## Documentation

- [Quickstart](https://github.com/EdgeMetric/mammothsdk/blob/main/mammoth-cli/docs/quickstart.md) and [authentication](https://github.com/EdgeMetric/mammothsdk/blob/main/mammoth-cli/docs/authentication.md)
- [Agent and CI usage](https://github.com/EdgeMetric/mammothsdk/blob/main/mammoth-cli/docs/agents.md) and [output and error formats](https://github.com/EdgeMetric/mammothsdk/blob/main/mammoth-cli/docs/reference/output-and-errors.md)
- [Command reference](https://github.com/EdgeMetric/mammothsdk/blob/main/mammoth-cli/docs/reference/commands.md) and [troubleshooting](https://github.com/EdgeMetric/mammothsdk/blob/main/mammoth-cli/docs/troubleshooting.md)
- [Production readiness](https://github.com/EdgeMetric/mammothsdk/blob/main/mammoth-cli/docs/production-readiness.md) and [capability matrix](https://github.com/EdgeMetric/mammothsdk/blob/main/mammoth-cli/docs/release-capability-matrix.md)
- [Release process](https://github.com/EdgeMetric/mammothsdk/blob/main/RELEASING.md) and [license](https://github.com/EdgeMetric/mammothsdk/blob/main/mammoth-cli/LICENSE)

## Core top-15 snapshot

This compact table is a navigation summary, not a family-wide qualification
claim. The linked matrix row is canonical; `Unassessed` means no support claim.

| Area | Capability | ID | Status | Evidence/limitation |
|---|---|---:|---|---|
| Project | List projects | REL-174 | Partial | One bounded project-list read. |
| Project | Create project | REL-431 | Unassessed | No owned project lifecycle evidence. |
| Project | Update project | REL-286 | Unassessed | No approved lifecycle evidence. |
| Project | Delete project | REL-037 | Unassessed | Protected project scope; no disposable project. |
| Dataset | Create dataset | REL-443 | Partial | Owned disposable create/readback/cleanup evidence. |
| Dataset | List datasets | REL-191 | Partial | Bounded list/readback evidence. |
| Dataset | Get dataset | REL-192 | Partial | One retained-resource read. |
| Dataset | Delete dataset | REL-044 | Partial | Owned delete and absence readback; variants remain untested. |
| View | Create/duplicate view | REL-446 | Partial | One disposable view lifecycle. |
| View | List views | REL-197 | Partial | One retained view/parent scope. |
| View | Get view | REL-198 | Partial | Positive and invalid-parent controls. |
| View | Pipeline task readback | REL-214 | Partial | Typed transforms require schema discovery; bounded task-list evidence. |
| Dashboard | Create dashboard | REL-326 | Unassessed | No current approved create fixture. |
| Dashboard | Get dashboard | REL-107 | Partial | One retained dashboard read. |
| Folder | Get folder | REL-224 | Full | Public CLI 1.1.12 receipt covers fields, filtered list, errors, lifecycle, and final absence; folder family remains incomplete. |

Use the [canonical matrix](https://github.com/EdgeMetric/mammothsdk/blob/main/mammoth-cli/docs/release-capability-matrix.md) for the full
528-row inventory and exact evidence links.
