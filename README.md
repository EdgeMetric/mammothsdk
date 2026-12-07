# mammoth-io

Python SDK for the [Mammoth Analytics](https://mammoth.io) platform. Build data pipelines, apply transformations, and export results -- all from Python.

[![PyPI](https://img.shields.io/pypi/v/mammoth-io)](https://pypi.org/project/mammoth-io/)
[![Python](https://img.shields.io/pypi/pyversions/mammoth-io)](https://pypi.org/project/mammoth-io/)

![Python SDK demo adding a Revenue column and exporting a sales CSV](https://raw.githubusercontent.com/EdgeMetric/mammothsdk/287f775176c841e94e478dd06e85bf56442753c5/docs/assets/sdk-live-terminal.gif)

*Recorded on Mammoth production.* [Open SDK GIF](https://raw.githubusercontent.com/EdgeMetric/mammothsdk/287f775176c841e94e478dd06e85bf56442753c5/docs/assets/sdk-live-terminal.gif) · [Run the SDK demo](docs/revenue-demo.md#python-sdk).

[Quick start](#quick-start) · [SDK documentation](#sdk-documentation) · [CLI demo](#command-line-interface-mammoth-cli)

## Installation

```bash
pip install -U mammoth-io
```

Requires Python 3.12 through 3.14.

## Quick Start

Fetch an existing view, print its column names, and read its first two rows.

1. In the Mammoth web app, open **Workspace settings → API Tokens** and create a token with access to the project.
2. Set `MAMMOTH_API_TOKEN` to that token in your environment. Replace the example project, dataset, and view IDs with your own.
3. Save the script as `inspect_view.py` and run `python inspect_view.py`.

```python
import asyncio
import os
from pprint import pprint

from mammoth import MammothClient


async def main() -> None:
    async with MammothClient(api_token=os.environ["MAMMOTH_API_TOKEN"]) as client:
        client.set_project_id(42)
        view = await client.views.get(1039, dataset_id=456)
        print(view.display_names)
        result = await view.data(limit=2)
        pprint(result["data"])


asyncio.run(main())
```

## SDK documentation

- [SDK examples](docs/sdk-examples.md) for transformations, filters, uploads, exports, and resource APIs.
- [API reference](docs/README.md) for installation, authentication, and the full SDK surface.

## Command-line interface (mammoth-cli)

![Mammoth CLI demo adding a Revenue column and exporting a sales CSV](https://raw.githubusercontent.com/EdgeMetric/mammothsdk/287f775176c841e94e478dd06e85bf56442753c5/docs/assets/cli-live-terminal.gif)

*Recorded on Mammoth production.* [Open CLI GIF](https://raw.githubusercontent.com/EdgeMetric/mammothsdk/287f775176c841e94e478dd06e85bf56442753c5/docs/assets/cli-live-terminal.gif) · [Run the CLI demo](docs/revenue-demo.md#cli).

Use the `mammoth` command to inspect data and run pipelines from your shell,
scripts, or coding agent. The installer sets up the CLI and its bundled agent skill.

```bash
curl -fsSL https://raw.githubusercontent.com/EdgeMetric/mammothsdk/main/mammoth-cli/installers/mammoth-install.sh | bash
```

See the [CLI README](mammoth-cli/README.md)
for login, a read-only preview, and the agent setup guide.

## MCP server

Connect an MCP client to `https://mcp.mammoth.io/mcp` and sign in with your
Mammoth account. For self-hosting, see the [MCP server README](mammoth-mcp-server/README.md).

See [RELEASING.md](RELEASING.md) for the maintainer release process.
