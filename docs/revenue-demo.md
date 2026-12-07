# Calculate revenue and export a CSV

Both demos import two sales rows into Mammoth, add a `Revenue` pipeline column
from `Quantity * Price`, and download the resulting view as a CSV.
The README GIFs use successful live responses from Mammoth with this sample.
The recordings omit wait time and redact resource IDs.

[Download retail-sales.csv](assets/retail-sales.csv) and save it in your working
directory. Use a Mammoth project where you can create a dataset. Each workflow
uploads a fresh dataset, so the transformation applies only to that sample.
Use a fresh working directory for each run to keep the output files separate.

## Python SDK

Install the SDK with `pip install -U mammoth-io`. Create an API token under
**Workspace settings → API Tokens** and set `MAMMOTH_API_TOKEN` in your
environment. Replace `42` with your project ID and save this as
`revenue_demo.py` alongside the CSV.

```python
import asyncio
import os
from pathlib import Path

from mammoth import MammothClient


async def main() -> None:
    output = Path("revenue.csv")
    if output.exists():
        raise FileExistsError(output)

    async with MammothClient(api_token=os.environ["MAMMOTH_API_TOKEN"]) as client:
        client.set_project_id(42)
        dataset_id = await client.files.upload("retail-sales.csv")
        if not isinstance(dataset_id, int):
            raise RuntimeError("Upload did not return a dataset ID.")
        print(f"Uploaded dataset {dataset_id}", flush=True)

        views = await client.views.list(dataset_id=dataset_id)
        if len(views) != 1:
            raise RuntimeError(
                f"Expected one view in dataset {dataset_id}. "
                "Open that dataset in Mammoth and select its imported view."
            )
        view = views[0]
        result = await view.math("Quantity * Price", new_column="Revenue")
        if result.get("status") == "staged":
            raise RuntimeError(f"Submit the draft in Mammoth for view {view.id}.")

        async with asyncio.timeout(60):
            while "Revenue" not in view.display_names:
                await asyncio.sleep(1)
                await view.refresh()

        path = await view.export.to_csv(str(output))
        print(f"Exported {path}")


asyncio.run(main())
```

Run `python revenue_demo.py` and open `revenue.csv`. If the metadata wait
times out, inspect the uploaded dataset and view before running the script again.

## CLI

Follow the [CLI installation and login steps](https://github.com/EdgeMetric/mammothsdk/blob/main/mammoth-cli/README.md#install).
Use `mammoth project list` to find your project ID, then upload the CSV.

```bash
mammoth file upload retail-sales.csv --project 42
```

Use the returned dataset ID in place of `456` below. List the views in that
dataset and use the imported view's ID in place of `1039`.

```bash
mammoth view list 456 --project 42
mammoth view transform math 1039 --project 42 \
  --input '{"dataset_id": 456, "expression": "Quantity * Price", "new_column": "Revenue"}'
mammoth view preview 1039 456 --project 42 --input '{"rows": 2}'
mammoth view export csv 1039 --project 42 \
  --input '{"dataset_id": 456, "output_path": "revenue.csv"}'
```

## Check the export

Open `revenue.csv` and check that it contains these values. Row order and
numeric formatting may vary.

| Region | Quantity | Price | Revenue |
| --- | ---: | ---: | ---: |
| West | 12 | 70 | 840 |
| East | 8 | 70 | 560 |

When you're done, you can delete the sample dataset you created from the
Mammoth web app.
