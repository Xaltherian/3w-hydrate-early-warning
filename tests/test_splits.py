import pandas as pd
import pytest

from hydrate.splits import leave_one_well_out


def _table():
    rows = [
        ("WELL-00001_a", "WELL-00001"),
        ("WELL-00001_b", "WELL-00001"),
        ("WELL-00002_a", "WELL-00002"),
        ("WELL-00003_a", "WELL-00003"),
        ("WELL-00003_b", "WELL-00003"),
        ("WELL-00003_c", "WELL-00003"),
        ("SIMULATED_a", None),
        ("DRAWN_a", None),
    ]
    return pd.DataFrame(rows, columns=["instance", "well"])


def test_no_well_on_both_sides():
    table = _table()
    well_of = dict(zip(table["instance"], table["well"], strict=True))
    folds = list(leave_one_well_out(table, extra_train=["SIMULATED_a", "DRAWN_a"]))
    for fold in folds:
        train_wells = {well_of[i] for i in fold.train if well_of[i] is not None}
        test_wells = {well_of[i] for i in fold.test}
        assert test_wells == {fold.held_out_well}
        assert not train_wells & test_wells
        assert not set(fold.train) & set(fold.test)


def test_every_real_instance_is_tested_exactly_once():
    table = _table()
    folds = list(leave_one_well_out(table))
    tested = [i for fold in folds for i in fold.test]
    real = table.loc[table["well"].notna(), "instance"].tolist()
    assert sorted(tested) == sorted(real)
    assert [f.held_out_well for f in folds] == ["WELL-00001", "WELL-00002", "WELL-00003"]


def test_instances_without_a_well_only_train_when_asked():
    table = _table()
    without = list(leave_one_well_out(table))
    assert all("SIMULATED_a" not in f.train + f.test for f in without)
    with_extra = list(leave_one_well_out(table, extra_train=["SIMULATED_a"]))
    assert all("SIMULATED_a" in f.train and "SIMULATED_a" not in f.test for f in with_extra)


def test_rejects_bad_input():
    table = _table()
    with pytest.raises(ValueError, match="twice"):
        list(leave_one_well_out(pd.concat([table, table.head(1)])))
    with pytest.raises(ValueError, match="also have a well"):
        list(leave_one_well_out(table, extra_train=["WELL-00002_a"]))
    with pytest.raises(ValueError, match="two wells"):
        list(leave_one_well_out(table.head(2)))
