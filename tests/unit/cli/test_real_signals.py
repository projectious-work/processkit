"""SIGINT and SIGTERM delivered to a real ``processkit`` process while
it writes several files (PK-CLI-029).

PK1-P8 follow-up (PK1-P2 implementation log): the interruption was
tested by injection through the write port only. Here the operating
system delivers the signal to a child process and the handlers that
``processkit`` installs receive it. The child differs from the product
in one point: after its first file write it waits until the test has
sent the signal, so that the signal arrives between two writes and the
result is the same on every run.
"""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

from fakes import repos
from fakes.context import services
from fakes.gitrepo import git
from fakes.mcpclient import cli, environment

S = services()
B = "https://schemas.projectious.work/processkit/v1/"
ENVELOPE = S.schemas.validator(B + "cli/result-envelope.schema.json")
NAMES = ("rule-a", "rule-b", "rule-c")

# The real entry point; only the pause after the first write is added.
DRIVER = """
import os, sys, time
from processkit.adapters.fs_local import LocalFileSystem

gate = sys.argv[1]
real = LocalFileSystem.write_atomic


def paused(self, path, data, **kwargs):
    real(self, path, data, **kwargs)
    if not os.path.exists(gate + "/written"):
        open(gate + "/written", "w").close()
        end = time.monotonic() + 30
        while not os.path.exists(gate + "/sent") and time.monotonic() < end:
            time.sleep(0.01)


LocalFileSystem.write_atomic = paused
from processkit.__main__ import main

sys.exit(main(sys.argv[2:]))
"""


def wait_for(path: Path, process: subprocess.Popen) -> None:
    end = time.monotonic() + 30
    while not path.exists():
        assert process.poll() is None, process.communicate()
        assert time.monotonic() < end, "the child never wrote a file"
        time.sleep(0.01)


@pytest.mark.req("PK-CLI-029", "PK-CLI-027", "PK-OUT-006")
@pytest.mark.parametrize(
    ("number", "code"), [(signal.SIGINT, 130), (signal.SIGTERM, 143)]
)
def test_a_real_signal_between_two_file_writes(
    repo: Path, tmp_path: Path, number: int, code: int
) -> None:
    assert cli("init", "--governing", "--yes", cwd=repo).returncode == 0
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "init")
    drafts = tmp_path / "drafts"
    drafts.mkdir()
    for name in NAMES:
        text = json.dumps(repos.standard(name))
        (drafts / f"{name}.json").write_text(text, encoding="utf-8")
    gate = tmp_path / "gate"
    gate.mkdir()
    argv = ["apply", "-f", str(drafts), "--yes", "-o", "json"]
    process = subprocess.Popen(
        [sys.executable, "-c", DRIVER, str(gate), *argv],
        cwd=repo,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=environment(),
    )
    try:
        wait_for(gate / "written", process)
        os.kill(process.pid, number)
        (gate / "sent").touch()
        out, err = process.communicate(timeout=60)
    finally:
        if process.poll() is None:
            process.kill()
            process.communicate()
    # The process ends by itself with the code, not by the signal.
    assert process.returncode == code, err
    assert "Traceback" not in out + err
    document = json.loads(out)
    ENVELOPE.validate(document)
    assert document["outcome"] == "cancelled"
    assert [d["code"] for d in document["diagnostics"]] == ["cli.interrupted"]
    assert document["diagnostics"][0]["category"] == "cancelled"
    planned = [change["path"] for change in document["plan"]["changes"]]
    assert len(planned) == len(NAMES)
    # Exactly the file written before the signal is reported and exists.
    changed = [change["path"] for change in document["changes"]]
    assert changed == planned[:1]
    assert document["changes"] == document["plan"]["changes"][:1]
    present = [path for path in planned if (repo / path).exists()]
    assert present == changed
    assert not list(repo.rglob(".*processkit-tmp-*"))
    status = git(repo, "status", "--porcelain", "--untracked-files=all")
    assert [line[3:] for line in status.splitlines()] == changed
