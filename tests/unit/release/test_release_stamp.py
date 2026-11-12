"""The build stamp read by the release-data adapter (PK-OUT-005)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from processkit.adapters import release_data
from processkit.adapters.release_data import PackageReleaseData
from processkit.core.operations.context import load_services
from tools.release import gates

COMMIT = "0123456789abcdef0123456789abcdef01234567"
TREE = "89abcdef0123456789abcdef0123456789abcdef"
ZEROS = "0" * 40


def stamped(tmp_path: Path, data: bytes) -> PackageReleaseData:
    path = tmp_path / "_stamp.json"
    path.write_bytes(data)
    source = PackageReleaseData()
    source._stamp = path
    return source


@pytest.mark.req("PK-OUT-005")
def test_a_source_tree_has_no_stamp_and_stays_unstamped() -> None:
    package = Path(release_data.__file__).resolve().parents[1]
    assert not (package / release_data.STAMP).exists()
    release = json.loads(PackageReleaseData().read("release.json"))
    assert "sourceCommit" not in release
    assert release["unstampedSourceCommit"] == ZEROS


@pytest.mark.req("PK-OUT-005", "PK-OUT-010")
def test_the_stamp_of_the_release_build_becomes_the_source_commit(
    tmp_path: Path,
) -> None:
    source = stamped(tmp_path, gates.stamp_bytes(COMMIT, TREE))
    plain = json.loads(PackageReleaseData().read("release.json"))
    release = json.loads(source.read("release.json"))
    assert release == {**plain, "sourceCommit": COMMIT}
    assert load_services(source).release["sourceCommit"] == COMMIT
    assert source.read("kinds.json") == PackageReleaseData().read("kinds.json")


def test_the_stamp_path_of_the_build_is_the_path_of_the_adapter() -> None:
    assert gates.STAMP == f"src/processkit/{release_data.STAMP}"
    stamp = json.loads(gates.stamp_bytes(COMMIT, TREE))
    assert stamp == {"sourceCommit": COMMIT, "sourceTree": TREE}


@pytest.mark.parametrize(
    "data",
    [b"{}", b'{"sourceCommit": "main"}', b'{"sourceCommit": 7}'],
)
def test_an_invalid_stamp_is_an_error_not_a_placeholder(
    tmp_path: Path, data: bytes
) -> None:
    with pytest.raises(ValueError, match="sourceCommit is not valid"):
        stamped(tmp_path, data).read("release.json")
