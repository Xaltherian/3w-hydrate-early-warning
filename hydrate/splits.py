"""Leave-one-well-out splits.

Each fold holds out every instance from one well for testing and trains on the rest, so no
well is ever on both sides. Instances with no well (simulated, hand-drawn) are never put in a
test set: pass them as `extra_train` if you want them in training.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Fold:
    held_out_well: str
    train: tuple[str, ...]
    test: tuple[str, ...]


def leave_one_well_out(
    instances: pd.DataFrame,
    id_col: str = "instance",
    well_col: str = "well",
    extra_train: Iterable[str] = (),
) -> Iterator[Fold]:
    """Yield one Fold per well, in sorted well order.

    `instances` needs one row per instance with an id column and a well column. Rows whose
    well is missing are left out of every fold; give their ids in `extra_train` to train on
    them.
    """
    if instances[id_col].duplicated().any():
        dupes = instances.loc[instances[id_col].duplicated(), id_col].tolist()
        raise ValueError(f"instance ids appear twice: {dupes[:5]}")

    with_well = instances[instances[well_col].notna()]
    extra = tuple(extra_train)
    clash = set(extra) & set(with_well[id_col])
    if clash:
        raise ValueError(f"extra_train ids also have a well: {sorted(clash)[:5]}")

    wells = sorted(with_well[well_col].astype(str).unique())
    if len(wells) < 2:
        raise ValueError(f"need at least two wells to split, found {len(wells)}")

    for well in wells:
        is_test = with_well[well_col].astype(str) == well
        test = tuple(with_well.loc[is_test, id_col])
        train = tuple(with_well.loc[~is_test, id_col]) + extra
        yield Fold(held_out_well=well, train=train, test=test)
