# Mammoth SDK and CLI

Build data pipelines, transform data, and export results from [Mammoth Analytics](https://mammoth.io) with `mammoth-cli` or the `mammoth-io` Python SDK.

[CLI](#cli) · [Python SDK](#python-sdk) · [MCP server](#mcp-server)

## CLI

![Mammoth CLI demo adding a Revenue column and exporting a sales CSV](https://raw.githubusercontent.com/EdgeMetric/mammothsdk/5cb06848f4798b3a9db333a677802e5b947175b0/docs/assets/cli-console.gif)

[Open CLI GIF](https://raw.githubusercontent.com/EdgeMetric/mammothsdk/5cb06848f4798b3a9db333a677802e5b947175b0/docs/assets/cli-console.gif) · [Run the CLI demo](docs/revenue-demo.md#cli).

Use the `mammoth` command to inspect data and run pipelines from your shell,
scripts, or coding agent. The installer sets up the CLI and its bundled agent skill.

```bash
curl -fsSL https://raw.githubusercontent.com/EdgeMetric/mammothsdk/main/mammoth-cli/installers/mammoth-install.sh | bash
```

See the [CLI README](mammoth-cli/README.md)
for login, a read-only preview, and the agent setup guide.

## Python SDK

[![PyPI](https://img.shields.io/pypi/v/mammoth-io)](https://pypi.org/project/mammoth-io/)
[![Python](https://img.shields.io/pypi/pyversions/mammoth-io)](https://pypi.org/project/mammoth-io/)

The demo uploads `retail-sales.csv`, calculates `Revenue = Quantity * Price`,
and downloads the transformed view as `revenue.csv`.

![Terminal showing the SDK source, a successful run, and the exported revenue rows](https://raw.githubusercontent.com/EdgeMetric/mammothsdk/2f8d90c7994869f21fa05d74572cb8e0c853d676/docs/assets/sdk-workflow-console.gif)

[Open SDK GIF](https://raw.githubusercontent.com/EdgeMetric/mammothsdk/2f8d90c7994869f21fa05d74572cb8e0c853d676/docs/assets/sdk-workflow-console.gif) · [Run the SDK demo](docs/revenue-demo.md#python-sdk).

### Installation

```bash
pip install -U mammoth-io
```

Requires Python 3.12 through 3.14.

### Quick Start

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

### SDK documentation

- [SDK examples](docs/sdk-examples.md) for transformations, filters, uploads, exports, and resource APIs.
- [API reference](docs/README.md) for installation, authentication, and the full SDK surface.

## MCP server

Connect an MCP client to `https://mcp.mammoth.io/mcp` and sign in with your
Mammoth account. For self-hosting, see the [MCP server README](mammoth-mcp-server/README.md).

See [RELEASING.md](RELEASING.md) for the maintainer release process.
