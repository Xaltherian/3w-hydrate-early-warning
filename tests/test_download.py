"""Download tests on a small local zip laid out like the figshare one. No network."""

import hashlib
import zipfile

import pytest

from hydrate.download import ZIP_NAME, extract, fetch_zip


@pytest.fixture
def fake_zip(tmp_path):
    src = tmp_path / "src" / "fake.zip"
    src.parent.mkdir()
    with zipfile.ZipFile(src, "w") as zf:
        zf.writestr("3W/dataset/dataset.ini", "[X]\nLABEL = 1\n")
        zf.writestr("3W/dataset/0/WELL-00001_20170201010207.parquet", b"a")
        zf.writestr("3W/dataset/8/SIMULATED_00001.parquet", b"b")
        zf.writestr("3W/dataset/9/DRAWN_00001.parquet", b"c")
        zf.writestr("3W/README.md", "not data")
    return src


def test_extract_all_and_some_labels(fake_zip, tmp_path):
    out = tmp_path / "all"
    assert extract(fake_zip, out) == 3
    assert (out / "3w" / "dataset.ini").is_file()
    assert (out / "3w" / "8" / "SIMULATED_00001.parquet").read_bytes() == b"b"
    assert not (out / "3w" / "README.md").exists()

    some = tmp_path / "some"
    assert extract(fake_zip, some, labels=[8, 9]) == 2
    assert not (some / "3w" / "0").exists()
    assert (some / "3w" / "dataset.ini").is_file()


def test_fetch_checks_the_sha256(fake_zip, tmp_path):
    url = fake_zip.as_uri()
    good = hashlib.sha256(fake_zip.read_bytes()).hexdigest()

    with pytest.raises(RuntimeError, match="SHA-256 mismatch"):
        fetch_zip(tmp_path / "bad", url=url, expected_sha256="0" * 64)
    assert not any((tmp_path / "bad").iterdir())  # no partial file left behind

    path = fetch_zip(tmp_path / "ok", url=url, expected_sha256=good)
    assert path.name == ZIP_NAME and path.read_bytes() == fake_zip.read_bytes()
    # A second call finds the verified copy and doesn't download again.
    assert fetch_zip(tmp_path / "ok", url="file:///nowhere", expected_sha256=good) == path
