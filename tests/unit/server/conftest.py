"""Fixtures of the real-process tests of the shared server: a Git
repository with the common fixture of access-control@v1, a test
issuer, and TLS material, shared by the tests of one module."""

from __future__ import annotations

import os
import time
from pathlib import Path

import pytest

from fakes import access as fixture
from fakes import identity
from fakes.server import Caller, Material, ServerProcess, operator_file

AUDIENCE = "https://pk.test/mcp"


class World:
    """One temporary directory with a repository, TLS files, and an
    issuer; it starts servers and makes callers."""

    def __init__(self, directory: Path) -> None:
        self.directory = directory
        self.issuer = identity.HttpsIssuer()
        self.material = Material(directory / "tls")
        self.servers: list[ServerProcess] = []
        self.serial = 0
        self.ca = identity.authority()

    def repository(self, *more: dict, name: str = "repo", docs=None) -> Path:
        from fakes.server import write_repository

        chosen = fixture.common_docs() if docs is None else list(docs)
        return write_repository(self.directory / name, *chosen, *more)

    def values(self, *authenticators: str, **more) -> dict:
        made = self.material.values(*authenticators)
        if "oidc" in authenticators:
            made["auth.oidc.issuer"] = self.issuer.url
            made["auth.oidc.audience"] = AUDIENCE
        made.update({key.replace("__", "."): v for key, v in more.items()})
        return made

    def config(self, values: dict, tail: str = "") -> Path:
        self.serial += 1
        path = self.directory / f"operator-{self.serial}.toml"
        return operator_file(path, values, tail)

    def start(
        self, root: Path, values: dict | None, *arguments: str, **options
    ) -> ServerProcess:
        config = None if values is None else self.config(values)
        env = {"SSL_CERT_FILE": self.material.bundle}
        env.update(options.pop("env", {}))
        server = ServerProcess(root, config, *arguments, env=env, **options)
        self.servers.append(server)
        return server

    def serve(self, root: Path, values: dict, *arguments: str, **options):
        return self.start(root, values, *arguments, **options).wait_ready()

    def token(self, sub="alice", groups=("engineering@example.com",), **more):
        algorithm = more.pop("algorithm", "RS256")
        extra = {
            key: more.pop(key)
            for key in ("key", "kid", "headers")
            if key in more
        }
        claims = identity.claims(
            sub, groups, now=time.time(), issuer=self.issuer.url, **more
        )
        return identity.token(claims, algorithm, **extra)

    def alice(self, server: ServerProcess) -> Caller:
        return Caller(server.port, token=self.token())

    def ci_bot(self, server: ServerProcess, *organizations: str) -> Caller:
        issued = self.ca.client("ci-bot", *(organizations or ("ops",)))
        return self.with_certificate(server, issued)

    def with_certificate(self, server: ServerProcess, issued, **more) -> Caller:
        return Caller(
            server.port, certificate=issued, directory=self.directory, **more
        )

    def close(self) -> None:
        for server in self.servers:
            if server.process.poll() is None:
                server.stop()
        self.issuer.close()


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    patch = pytest.MonkeyPatch()
    home = tmp_path_factory.mktemp("home")
    for name in list(os.environ):
        if name.startswith(("PROCESSKIT_", "GIT_")):
            patch.delenv(name)
    for name, value in (
        ("HOME", str(home)),
        ("GIT_CONFIG_GLOBAL", str(home / "gitconfig")),
        ("GIT_CONFIG_NOSYSTEM", "1"),
        ("GIT_TERMINAL_PROMPT", "0"),
        ("GIT_AUTHOR_NAME", "Test"),
        ("GIT_AUTHOR_EMAIL", "test@example.invalid"),
        ("GIT_COMMITTER_NAME", "Test"),
        ("GIT_COMMITTER_EMAIL", "test@example.invalid"),
    ):
        patch.setenv(name, value)
    made = World(tmp_path_factory.mktemp("world"))
    yield made
    made.close()
    patch.undo()
