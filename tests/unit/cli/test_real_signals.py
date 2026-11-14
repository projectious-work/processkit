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


# PK1-P8 verification round 3, V3-06: the signal reaches the process
# while its last Git process runs, or as it ends; no step of the
# command checks for it afterwards. The driver sends it from inside
# ``GitCli.status`` (the last Git call, for the envelope's revision),
# after Git answered.
LAST_GIT_CALL = """
import os, signal, sys
from processkit.adapters.git_cli import GitCli

number = int(sys.argv[1])
real = GitCli.status


def status(self, *args, **kwargs):
    answer = real(self, *args, **kwargs)
    os.kill(os.getpid(), number)
    return answer


GitCli.status = status
from processkit.__main__ import main

sys.exit(main(sys.argv[2:]))
"""


def _governed(root: Path) -> None:
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    assert cli("init", "--governing", "--yes", cwd=root).returncode == 0
    assert (
        cli("create", "standard", "rule-a", "--yes", cwd=root).returncode == 0
    )
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "c")


@pytest.mark.req("PK-CLI-029", "PK-CLI-027")
@pytest.mark.parametrize(
    ("number", "code"), [(signal.SIGINT, 130), (signal.SIGTERM, 143)]
)
@pytest.mark.parametrize(
    "argv",
    [
        ("format", "--yes"),
        ("lock", "--yes"),
        ("fetch",),
        ("validate",),
    ],
)
def test_v306_a_signal_at_the_last_git_call_is_the_outcome(
    git_env: Path, argv: tuple[str, ...], number: int, code: int
) -> None:
    """Before, ``format`` with nothing to format, ``lock`` with a
    current lock, and ``fetch`` ended ``succeeded``, exit 0: a pending
    signal was reported only for a result without a plan."""
    company = git_env / "company"
    _governed(company)
    root = git_env / "work"
    _governed(root)
    toml = root / "processkit.toml"
    toml.write_text(
        toml.read_text("utf-8")
        + f'\n[[upstream]]\nname = "company"\nsource = "{company}"\n'
        'ref = "main"\n',
        encoding="utf-8",
    )
    assert cli("fetch", cwd=root).returncode == 0
    assert cli("lock", "--yes", cwd=root).returncode == 0
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "lock")
    process = subprocess.run(
        [sys.executable, "-c", LAST_GIT_CALL, str(number), *argv, "-o", "json"],
        cwd=root,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        env=environment(),
        timeout=120,
    )
    assert process.returncode == code, (process.stdout, process.stderr)
    assert "Traceback" not in process.stdout + process.stderr
    document = json.loads(process.stdout)
    ENVELOPE.validate(document)
    assert document["outcome"] == "cancelled"
    assert "cli.interrupted" in [d["code"] for d in document["diagnostics"]]
    assert document.get("changes", []) == []
    assert git(root, "status", "--porcelain") == ""


# A signal while the CLI modules are imported, and one after the result
# was written (V3-06: some runs ended by SIGTERM without output).
DURING_IMPORT = """
import importlib.abc, os, sys

number = int(sys.argv[1])


class Signal(importlib.abc.MetaPathFinder):
    def find_spec(self, name, path=None, target=None):
        if name == "processkit.cli.main":
            sys.meta_path.remove(self)
            os.kill(os.getpid(), number)
        return None


sys.meta_path.insert(0, Signal())
from processkit.__main__ import main

sys.exit(main(sys.argv[2:]))
"""

AFTER_RESULT = """
import atexit, os, signal, sys

number = int(sys.argv[1])
# Runs while the interpreter shuts down, after the result was written.
atexit.register(os.kill, os.getpid(), number)
from processkit.__main__ import main

code = main(sys.argv[2:])
# CPython restores the default action of a signal with a Python
# handler during shutdown (after atexit), but leaves an ignored one.
for each in (signal.SIGINT, signal.SIGTERM):
    assert signal.getsignal(each) is signal.SIG_IGN, signal.getsignal(each)
sys.exit(code)
"""


@pytest.mark.req("PK-CLI-029", "PK-CLI-027")
@pytest.mark.parametrize(
    ("number", "code"), [(signal.SIGINT, 130), (signal.SIGTERM, 143)]
)
@pytest.mark.parametrize("moment", ["import", "after"])
def test_v306_no_run_ends_by_the_signal_without_a_result(
    repo: Path, number: int, code: int, moment: str
) -> None:
    """The handlers are installed before the CLI is imported and stay
    until the process ends. A signal during the imports is reported as
    ``cli.interrupted``; one after the result was written changes
    nothing (before: the process ended by SIGTERM, or by a
    ``KeyboardInterrupt`` traceback, after the handlers were removed)."""
    assert cli("init", "--governing", "--yes", cwd=repo).returncode == 0
    driver = DURING_IMPORT if moment == "import" else AFTER_RESULT
    process = subprocess.run(
        [sys.executable, "-c", driver, str(number), "validate", "-o", "json"],
        cwd=repo,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        env=environment(),
        timeout=120,
    )
    assert "Traceback" not in process.stdout + process.stderr
    document = json.loads(process.stdout)
    if moment == "import":
        assert process.returncode == code, process.stderr
        assert document["outcome"] == "cancelled"
        assert [d["code"] for d in document["diagnostics"]] == [
            "cli.interrupted"
        ]
    else:
        assert process.returncode == 0, process.stderr
        assert document["outcome"] == "succeeded"
