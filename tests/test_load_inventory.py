"""Loader and inventory tests.

The first group builds a tiny fake dataset in a temp folder (made-up values), so it runs
anywhere. The last test reads the real 3W files and skips when they haven't been downloaded.
"""

import matplotlib

matplotlib.use("Agg")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pytest  # noqa: E402

from hydrate import plots  # noqa: E402
from hydrate.inventory import by_source, by_well  # noqa: E402
from hydrate.load import (  # noqa: E402
    DEFAULT_ROOT,
    event_labels,
    hydrate_instances,
    list_instances,
    load_instance,
    parse_name,
    transient_offset,
)

INI = """
[VERSION]
VERSION = 2.0.0

[EVENTS]
TRANSIENT_OFFSET = 100

[NORMAL]
LABEL = 0

[HYDRATE_IN_PRODUCTION_LINE]
LABEL = 8
TRANSIENT = True

[HYDRATE_IN_SERVICE_LINE]
LABEL = 9
TRANSIENT = True
"""

FILES = {
    0: ["WELL-00001_20170201010207"],
    8: ["WELL-00001_20180101000000", "WELL-00002_20190101000000", "SIMULATED_00001"],
    9: ["WELL-00002_20190202000000", "SIMULATED_00001", "DRAWN_00001"],
}


@pytest.fixture
def fake_root(tmp_path):
    (tmp_path / "dataset.ini").write_text(INI)
    idx = pd.date_range("2020-01-01", periods=5, freq="1s", name="timestamp")
    frame = pd.DataFrame({"P-TPT": np.arange(5.0), "class": [0, 0, 108, 8, 8]}, index=idx)
    for label, stems in FILES.items():
        (tmp_path / str(label)).mkdir()
        for stem in stems:
            frame.to_parquet(tmp_path / str(label) / f"{stem}.parquet")
    return tmp_path


def test_parse_name():
    real = parse_name("WELL-00012_20170201010207")
    assert real["source"] == "real" and real["well"] == "WELL-00012"
    assert real["start"] == pd.Timestamp("2017-02-01 01:02:07")
    assert parse_name("SIMULATED_00003")["source"] == "simulated"
    assert parse_name("DRAWN_00003") == {"source": "drawn", "well": None, "start": pd.NaT}
    with pytest.raises(ValueError):
        parse_name("WELL-1_2017")


def test_labels_come_from_the_ini(fake_root):
    assert event_labels(fake_root) == {
        "HYDRATE_IN_PRODUCTION_LINE": 8,
        "HYDRATE_IN_SERVICE_LINE": 9,
    }
    assert transient_offset(fake_root) == 100


def test_list_instances_keeps_sources_apart(fake_root):
    df = hydrate_instances(fake_root)
    assert sorted(df["label"].unique()) == [8, 9]
    assert df["instance"].is_unique  # SIMULATED_00001 is under both labels
    assert set(df.loc[df["source"] == "real", "well"]) == {"WELL-00001", "WELL-00002"}
    assert df.loc[df["source"] != "real", "well"].isna().all()
    assert sorted(df["source"].unique()) == ["drawn", "real", "simulated"]
    assert len(list_instances(fake_root)) == 7  # every label folder when none are named


def test_inventory_tables(fake_root):
    df = hydrate_instances(fake_root)
    src = by_source(df)
    assert src.loc[8, "real"] == 2 and src.loc[9, "drawn"] == 1 and src.loc["all", "all"] == 6
    wells = by_well(df)
    assert wells.loc["WELL-00002", 8] == 1 and wells.loc["WELL-00002", 9] == 1


def test_load_and_plot(fake_root):
    df = hydrate_instances(fake_root)
    frame = load_instance(df["path"].iloc[0])
    assert frame.index.name == "timestamp" and "class" in frame
    fig = plots.instance(frame, ["P-TPT"], title="test")
    assert fig.axes
    fig2 = plots.counts(by_source(df))
    fig3 = plots.lead_time_vs_false_alarms([1, 2], [0.1, 0.2], labels=["a", "b"])
    for f in (fig, fig2, fig3):
        matplotlib.pyplot.close(f)


def test_spans():
    s = pd.Series([0, 0, 108, 108, 8, np.nan, 8])
    assert list(plots._spans(s)) == [(0, 2, 0), (2, 4, 108), (4, 5, 8), (6, 7, 8)]
    # A label that lasts one sample still gets a span with a width, at the end too.
    assert list(plots._spans(pd.Series([0, 108, 8]))) == [(0, 1, 0), (1, 2, 108), (2, 3, 8)]
    # Missing labels of any kind are skipped, not compared.
    assert list(plots._spans(pd.Series([0, pd.NA, 8], dtype=object))) == [(0, 1, 0), (2, 3, 8)]
    idx = pd.date_range("2020-01-01", periods=3, freq="1s")
    spans = list(plots._spans(pd.Series([0, 0, 8], index=idx)))
    assert spans[-1] == (idx[2], idx[2] + pd.Timedelta("1s"), 8)


needs_data = pytest.mark.skipif(
    not (DEFAULT_ROOT / "dataset.ini").is_file(), reason="3W data not downloaded"
)


@pytest.mark.data
@needs_data
def test_real_dataset_reads():
    df = hydrate_instances()
    assert len(df) > 0
    assert df["instance"].is_unique
    assert (df.loc[df["source"] == "real", "well"].str.match(r"WELL-\d{5}$")).all()
    frame = load_instance(df.loc[df["source"] == "real", "path"].iloc[0])
    assert isinstance(frame.index, pd.DatetimeIndex)
    assert {"class", "state"} <= set(frame.columns)
