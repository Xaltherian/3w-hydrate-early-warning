"""Find and load 3W instances, keeping real, simulated and hand-drawn ones apart.

Layout after `python -m hydrate.download`:

    data/raw/3w/dataset.ini
    data/raw/3w/<label>/WELL-00001_20170201010207.parquet   real: well 00001, start time
    data/raw/3w/<label>/SIMULATED_00001.parquet             simulated
    data/raw/3w/<label>/DRAWN_00001.parquet                 hand-drawn

The source comes from the file name, as in 3W_DATASET_STRUCTURE.md. The hydrate labels come
from dataset.ini rather than being typed in here.
"""

from __future__ import annotations

import configparser
import re
from collections.abc import Iterable
from pathlib import Path

import pandas as pd

from hydrate.download import DATASET_DIR, DEFAULT_DEST

DEFAULT_ROOT = DEFAULT_DEST / DATASET_DIR
HYDRATE_EVENTS = ("HYDRATE_IN_PRODUCTION_LINE", "HYDRATE_IN_SERVICE_LINE")

_NAME = re.compile(
    r"^(?:(?P<well>WELL-\d{5})_(?P<start>\d{14})|(?P<sim>SIMULATED)_\d+|(?P<drawn>DRAWN)_\d+)$"
)


def read_ini(root: str | Path = DEFAULT_ROOT) -> configparser.ConfigParser:
    ini = Path(root) / "dataset.ini"
    if not ini.is_file():
        raise FileNotFoundError(f"{ini} not found; run `python -m hydrate.download` first")
    cp = configparser.ConfigParser()
    cp.optionxform = str  # keep the case of keys such as LABEL
    cp.read(ini, encoding="utf-8")
    return cp


def event_labels(
    root: str | Path = DEFAULT_ROOT, events: Iterable[str] = HYDRATE_EVENTS
) -> dict[str, int]:
    """Map each event name to its label, as dataset.ini gives it."""
    cp = read_ini(root)
    out = {}
    for name in events:
        if not cp.has_section(name):
            raise KeyError(f"dataset.ini has no [{name}] section")
        out[name] = cp.getint(name, "LABEL")
    return out


def transient_offset(root: str | Path = DEFAULT_ROOT) -> int:
    """What dataset.ini adds to a label to mark the transient before an event settles."""
    cp = read_ini(root)
    for section in cp.sections():
        if cp.has_option(section, "TRANSIENT_OFFSET"):
            return cp.getint(section, "TRANSIENT_OFFSET")
    raise KeyError("TRANSIENT_OFFSET not found in dataset.ini")


def parse_name(stem: str) -> dict:
    """Source, well and start time from an instance file name (without .parquet)."""
    m = _NAME.match(stem)
    if m is None:
        raise ValueError(f"not a 3W instance name: {stem!r}")
    if m["well"]:
        start = pd.to_datetime(m["start"], format="%Y%m%d%H%M%S")
        return {"source": "real", "well": m["well"], "start": start}
    return {"source": "simulated" if m["sim"] else "drawn", "well": None, "start": pd.NaT}


def list_instances(
    root: str | Path = DEFAULT_ROOT, labels: Iterable[int] | None = None
) -> pd.DataFrame:
    """One row per instance file: instance id, label, source, well, start, path.

    The id is "<label>/<file stem>", since the same SIMULATED_ name can appear under two
    labels. `labels=None` lists every label folder present.
    """
    root = Path(root)
    if not root.is_dir():
        raise FileNotFoundError(f"{root} not found; run `python -m hydrate.download` first")
    if labels is None:
        folders = sorted(
            (p for p in root.iterdir() if p.is_dir() and p.name.isdigit()),
            key=lambda p: int(p.name),
        )
    else:
        folders = [root / str(int(x)) for x in labels]

    rows = []
    for folder in folders:
        if not folder.is_dir():
            continue
        for f in sorted(folder.glob("*.parquet")):
            info = parse_name(f.stem)
            rows.append(
                {
                    "instance": f"{folder.name}/{f.stem}",
                    "label": int(folder.name),
                    **info,
                    "path": f,
                }
            )
    df = pd.DataFrame(rows, columns=["instance", "label", "source", "well", "start", "path"])
    return df.astype({"label": "int64"})


def hydrate_instances(root: str | Path = DEFAULT_ROOT) -> pd.DataFrame:
    """list_instances for the hydrate labels named in dataset.ini."""
    return list_instances(root, event_labels(root).values())


def load_instance(path: str | Path, columns: list[str] | None = None) -> pd.DataFrame:
    """Read one instance. The index is the timestamp; `class` and `state` are label columns."""
    return pd.read_parquet(path, columns=columns)
