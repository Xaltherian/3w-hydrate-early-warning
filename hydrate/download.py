"""Download 3W Dataset 2.0.0 from its official figshare record and unpack it under data/raw.

Source: Petrobras, 3W Dataset 2.0.0, figshare, https://doi.org/10.6084/m9.figshare.29205836.v1
(code and docs: https://github.com/petrobras/3W). The data files are licensed CC BY 4.0
(https://creativecommons.org/licenses/by/4.0/). Cite:

    Vaz Vargas, R.E., de Melo Junior, A.J., de Campos Lima, C.B. et al. 3W Dataset 2.0.0:
    a realistic and public dataset with rare undesirable real events in oil wells.
    Sci Data 13, 949 (2026). https://doi.org/10.1038/s41597-026-07225-z

The zip is about 1.8 GB. It is checked against the SHA-256 that Petrobras's own toolkit pins
(ThreeWToolkit/utils/downloader.py). data/raw is git-ignored: the data never goes in this repo.

    uv run python -m hydrate.download              # every label
    uv run python -m hydrate.download --labels 0 8 9
"""

from __future__ import annotations

import argparse
import hashlib
import re
import shutil
import sys
import urllib.request
import zipfile
from collections.abc import Iterable
from pathlib import Path

VERSION = "2.0.0"
FILE_URL = "https://ndownloader.figshare.com/files/55019255"
ZIP_NAME = "3w_dataset_2.0.0.zip"
ZIP_BYTES = 1_794_819_830
ZIP_SHA256 = "c037a6a9d5dcc9b2add7b9ea413f5cff367c57bad3a93faac1d1d32da27fcbea"

DEFAULT_DEST = Path(__file__).resolve().parent.parent / "data" / "raw"
DATASET_DIR = "3w"  # unpacked to <dest>/3w/<label>/<file>.parquet, plus dataset.ini

# The 2.0.0 zip holds <label>/<file>.parquet and dataset.ini at its root. A copy of the git
# repo has them under dataset/; both are accepted.
_PARQUET = re.compile(r"(?:^|/)(\d+)/([^/]+\.parquet)$")
_INI = re.compile(r"(?:^|/)dataset\.ini$")


def sha256_of(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while block := f.read(chunk):
            h.update(block)
    return h.hexdigest()


def fetch_zip(dest: Path, url: str = FILE_URL, expected_sha256: str = ZIP_SHA256) -> Path:
    """Download the zip into dest, unless a copy with the right checksum is already there."""
    dest.mkdir(parents=True, exist_ok=True)
    target = dest / ZIP_NAME
    if target.exists():
        print(f"checking existing {target.name} ...")
        if sha256_of(target) == expected_sha256:
            return target
        print("checksum doesn't match; downloading again")

    part = target.with_suffix(".zip.part")
    req = urllib.request.Request(url, headers={"User-Agent": "3w-hydrate-early-warning"})
    h = hashlib.sha256()
    done = 0
    with urllib.request.urlopen(req) as resp, part.open("wb") as out:
        total = int(resp.headers.get("Content-Length") or ZIP_BYTES)
        while block := resp.read(1 << 20):
            out.write(block)
            h.update(block)
            done += len(block)
            if done % (100 << 20) < (1 << 20):
                print(f"  {done / 1e6:,.0f} / {total / 1e6:,.0f} MB", flush=True)
    if h.hexdigest() != expected_sha256:
        part.unlink()
        raise RuntimeError(f"SHA-256 mismatch: expected {expected_sha256}, got {h.hexdigest()}")
    part.replace(target)
    return target


def extract(zip_path: Path, dest: Path, labels: Iterable[int] | None = None) -> int:
    """Unpack the Parquet files (only the given labels, if any) and dataset.ini.

    Returns the number of Parquet files written.
    """
    wanted = None if labels is None else {str(int(x)) for x in labels}
    out_root = dest / DATASET_DIR
    count = 0
    with zipfile.ZipFile(zip_path) as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            if _INI.search(info.filename):
                target = out_root / "dataset.ini"
            elif m := _PARQUET.search(info.filename):
                label, name = m.groups()
                if wanted is not None and label not in wanted:
                    continue
                target = out_root / label / name
                count += 1
            else:
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info) as src, target.open("wb") as dst:
                shutil.copyfileobj(src, dst)
    return count


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(
        prog="python -m hydrate.download", description=__doc__.split("\n")[0]
    )
    ap.add_argument("--dest", type=Path, default=DEFAULT_DEST)
    ap.add_argument("--labels", type=int, nargs="+", help="only unpack these label folders")
    ap.add_argument("--keep-zip", action="store_true", help="keep the zip after unpacking")
    args = ap.parse_args(argv)

    print(
        f"3W Dataset {VERSION}, CC BY 4.0, by Petrobras. See hydrate/download.py for the citation."
    )
    zip_path = fetch_zip(args.dest)
    n = extract(zip_path, args.dest, args.labels)
    if n == 0:
        sys.exit("no Parquet files matched; is the zip's layout what this script expects?")
    print(f"unpacked {n} instance files to {args.dest / DATASET_DIR}")
    if not args.keep_zip:
        zip_path.unlink()


if __name__ == "__main__":
    main()
