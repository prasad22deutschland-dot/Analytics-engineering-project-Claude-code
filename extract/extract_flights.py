"""Download the BTS On-Time Performance zip for December 2022 into data/raw/flights/.

Cached: if a valid zip is already there, nothing is downloaded.
Run:  .venv/python.exe extract/extract_flights.py
"""

import sys
import zipfile
from pathlib import Path

import requests

from config import BTS_URL, BTS_ZIP_NAME, FLIGHTS_RAW_DIR


def is_valid_zip(path: Path) -> bool:
    # BTS sometimes answers with an HTML error page; a real zip must open and contain a CSV.
    if not path.exists() or not zipfile.is_zipfile(path):
        return False
    with zipfile.ZipFile(path) as z:
        return any(name.lower().endswith(".csv") for name in z.namelist())


def download(url: str, target: Path) -> None:
    # Write to a .part file first, rename only when complete, so an interrupted
    # download never looks like a finished cached file.
    part = target.with_suffix(target.suffix + ".part")
    with requests.get(url, stream=True, timeout=120) as r:
        r.raise_for_status()
        with open(part, "wb") as f:
            for chunk in r.iter_content(chunk_size=1 << 20):
                f.write(chunk)
    if not is_valid_zip(part):
        part.unlink()
        sys.exit("download failed: the file from BTS is not a valid zip with a CSV inside")
    part.replace(target)


def main() -> None:
    FLIGHTS_RAW_DIR.mkdir(parents=True, exist_ok=True)
    target = FLIGHTS_RAW_DIR / BTS_ZIP_NAME

    if is_valid_zip(target):
        print(f"skipped (already cached): {target.name}")
    else:
        print(f"downloading: {BTS_URL}")
        download(BTS_URL, target)
        print(f"saved: {target.name}")

    with zipfile.ZipFile(target) as z:
        csvs = [n for n in z.namelist() if n.lower().endswith(".csv")]
    print(f"size: {target.stat().st_size / 1e6:.1f} MB | CSV inside: {csvs}")


if __name__ == "__main__":
    main()
