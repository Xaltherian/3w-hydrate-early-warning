"""Count the hydrate instances: per label and source, and per well for the real ones.

It prints counts only. Whether they are enough for a fair leave-one-well-out test is a
judgement for the write-up, not for this script.

    uv run python -m hydrate.inventory
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from hydrate.load import DEFAULT_ROOT, event_labels, list_instances


def by_source(instances: pd.DataFrame) -> pd.DataFrame:
    """Instances per label (rows) and source (columns), with totals."""
    table = pd.crosstab(instances["label"], instances["source"], margins=True, margins_name="all")
    return table.reindex(columns=["real", "simulated", "drawn", "all"], fill_value=0)


def by_well(instances: pd.DataFrame) -> pd.DataFrame:
    """Real instances per well (rows) and label (columns), with totals."""
    real = instances[instances["source"] == "real"]
    return pd.crosstab(real["well"], real["label"], margins=True, margins_name="all")


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="python -m hydrate.inventory")
    ap.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = ap.parse_args(argv)

    labels = event_labels(args.root)
    instances = list_instances(args.root, labels.values())
    print("Labels from dataset.ini:", ", ".join(f"{k} = {v}" for k, v in labels.items()))
    print("\nInstances by label and source:")
    print(by_source(instances).to_string())
    print("\nReal instances by well and label:")
    print(by_well(instances).to_string())


if __name__ == "__main__":
    main()
