"""Acquire the Corby source CSV once, preserving the provider's field values."""
from pathlib import Path
from io import BytesIO

import pandas as pd
import requests

from analysis.pipeline import DATASET_PATH

URL = "https://environment.data.gov.uk/water-quality/sampling-point/AN-CORBY/observation"
HEADERS = {"API-Version": "1", "Accept": "text/csv", "CSV-Header": "present"}


def download_source():
    pages = []
    offset = 0
    while True:
        response = requests.get(
            URL, params={"determinand": "0076", "limit": 250, "skip": offset},
            headers=HEADERS, timeout=60
        )
        response.raise_for_status()
        if not response.content.strip():
            break
        header, separator, records = response.content.partition(b"\n")
        count = len(pd.read_csv(BytesIO(response.content)))
        if not count:
            break
        if pages and header.rstrip() != first_header.rstrip():
            raise ValueError("The provider changed CSV columns between pages.")
        if not pages:
            first_header = header
            pages.append(header + separator)
        pages.append(records)
        offset += count
        if count < 250:
            break
        if not records.endswith(b"\n"):
            pages.append(b"\n")
    if not pages:
        raise ValueError("The provider returned no Corby temperature records.")
    return b"".join(pages)


if __name__ == "__main__":
    path = Path(DATASET_PATH)
    if path.exists():
        print(f"Archived source already present at {path}.")
    else:
        source = download_source()
        path.parent.mkdir(parents=True, exist_ok=True)
        # Publish a complete file without overwriting an existing archive.
        from tempfile import NamedTemporaryFile
        import os
        with NamedTemporaryFile(dir=path.parent) as tmp:
            tmp.write(source)
            tmp.flush()
            os.link(tmp.name, path)
        print(f"Archived {len(pd.read_csv(path))} source records at {path}.")
