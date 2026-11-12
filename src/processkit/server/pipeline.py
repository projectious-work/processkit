"""One request of the shared server, in the fixed order of
security@v1 ``check_order`` and access-control@v1 ``request_order``
(invariant I-39; baseline E-02, N-10 to N-14; review F-02, F-03,
F-14, F-19, F-23).

Pure over ports and plain values: the connection hands in the request
head, the peer facts, and a function that reads the body only when
this module asks for it. No body byte is read before authentication
and the limits have passed. The principal comes from the
authenticator chain of this request and from nowhere else."""

from __future__ import annotations

import uuid
from collections.abc import Callable, Mapping, Sequence
from typing import Any, Protocol

from processkit.core.ports import Clock, Principal
from processkit.mcp.endpoint import McpEndpoint
from processkit.mcp.scheduler import CancelToken
from processkit.server import limits
from processkit.server.auth import chain, oidc, proxy
from processkit.server.auth.principal import PeerFacts, limit_identity
from processkit.server.events import MAX_ORIGIN, ServerLog
from processkit.server.http import checks, responses, routes
from processkit.server.http.responses import Response
from processkit.server.http11 import BodyFailure, ReadBody, RequestHead
from processkit.server.settings import ServerSettings

WARNING = "warning"
MALFORMED = "security.malformed-input"
HEADER_TIMEOUT = "security.header-timeout"
CERTIFICATE_REJECTED = "access.certificate-rejected"
UNAUTHENTICATED = "access.unauthenticated"
TOO_LARGE = "mcp-context-serving.request-too-large"
TIMEOUT = "mcp-context-serving.request-timeout"
CONCURRENCY = "mcp-context-serving.concurrency-limit"
INVALID_REQUEST = -32600
CONCURRENCY_LIMIT = -32000
REQUEST_TIMEOUT = -32001
JSON_TYPE = "application/json"
VERSION_HEADER = "mcp-protocol-version"
RETRY_NOW = ("Retry-After", "1")


class Health(Protocol):
    def state(self) -> str: ...


class Runner(Protocol):
    def run(
        self, work: Callable[[], Any], deadline: float, done: Callable[[], None]
    ) -> tuple[bool, Any]: ...


class Pipeline:
    """Checks, authentication, limits, and the MCP endpoint behind
    ``/mcp``; the answers of ``/healthz`` and of the metadata path."""

    def __init__(
        self,
        *,
        settings: ServerSettings,
        endpoint: McpEndpoint,
        health: Health,
        authenticators: Sequence[chain.Authenticator],
        limiter: limits.Limiter,
        runner: Runner,
        clock: Clock,
        log: ServerLog,
        messages: Mapping[str, str],
        versions: Sequence[str],
        proxy_authenticator: chain.Authenticator | None = None,
    ) -> None:
        self._settings = settings
        self._endpoint = endpoint
        self._health = health
        self._authenticators = tuple(authenticators)
        self._limiter = limiter
        self._runner = runner
        self._clock = clock
        self._log = log
        self._messages = messages
        self._versions = tuple(versions)
        self._proxy = proxy_authenticator

    # -- rejections of the transport (called by the connection) -------
    def _reject(
        self,
        code: str,
        correlation: str,
        headers: tuple[tuple[str, str], ...] = (),
        close: bool = False,
        **fields: Any,
    ) -> Response:
        made = responses.rejection(code, self._messages[code], headers, close)
        self._log.emit(
            WARNING,
            code,
            self._messages[code],
            correlation,
            {"status": made.status, **fields},
        )
        return responses.finish(made)

    def transport_rejection(self, code: str) -> Response:
        return self._reject(code, uuid.uuid4().hex, close=True)

    def connection_limit(self) -> Response:
        return self._reject(
            "security.connection-limit",
            uuid.uuid4().hex,
            (RETRY_NOW,),
            close=True,
        )

    def malformed(self, correlation: str | None = None) -> Response:
        """HTTP 400 with an empty body; the connection closes
        (baseline N-11)."""
        self._log.emit(
            WARNING,
            MALFORMED,
            "the request is not valid HTTP/1.1",
            correlation or uuid.uuid4().hex,
            {"status": 400},
        )
        return responses.finish(Response(400, (), b"", True))

    def header_timeout(self) -> None:
        self._log.emit(
            WARNING,
            HEADER_TIMEOUT,
            self._messages[HEADER_TIMEOUT],
            uuid.uuid4().hex,
        )

    def certificate_rejected(
        self, reason: str, cause: str | None = None
    ) -> None:
        """``reason`` is one of the five of the contract; ``cause``
        tells the operator why a certificate is untrusted when the
        configuration is the cause (V-07)."""
        fields = {"reason": reason}
        if cause is not None:
            fields["cause"] = cause
        self._log.emit(
            WARNING,
            CERTIFICATE_REJECTED,
            self._messages[CERTIFICATE_REJECTED],
            uuid.uuid4().hex,
            fields,
        )

    # -- answers of the endpoint's protocol ---------------------------
    def _limit_error(
        self, identifier: Any, rpc: int, code: str, key: str, maximum: int
    ) -> bytes:
        made = self._endpoint.make(
            code,
            evidence={"limit": key, "maximum": maximum},
            limit=key,
            maximum=maximum,
        )
        return self._endpoint.error(identifier, rpc, made)

    def _too_large(self) -> Response:
        body = self._limit_error(
            None,
            INVALID_REQUEST,
            TOO_LARGE,
            "mcp.max-request-bytes",
            self._settings.max_request_bytes,
        )
        return responses.finish(Response(413, (), body, True))

    def _invalid(self, status: int, argument: str, reason: str) -> Response:
        made = self._endpoint.protocol.invalid(argument, reason)
        body = self._endpoint.error(None, INVALID_REQUEST, made)
        return responses.finish(Response(status, (), body, True))

    def _static_problem(self, head: RequestHead) -> Response | None:
        """Problems of the head that depend on no counter: a declared
        length over the limit, the content type, the protocol
        version."""
        lengths = head.values("content-length")
        if lengths and int(lengths[0]) > self._settings.max_request_bytes:
            return self._too_large()
        kinds = head.values("content-type")
        media = kinds[0].partition(";")[0].strip().lower() if kinds else ""
        if len(kinds) != 1 or media != JSON_TYPE:
            return self._invalid(
                415, "Content-Type", "it is not application/json"
            )
        versions = head.values(VERSION_HEADER)
        if versions and (
            len(versions) != 1 or versions[0].strip() not in self._versions
        ):
            return self._invalid(
                400, "MCP-Protocol-Version", "the version is not supported"
            )
        return None

    # -- one request --------------------------------------------------
    def handle(
        self, head: RequestHead, peer: PeerFacts | None, read_body: ReadBody
    ) -> Response | None:
        """The response of one request, or None to close without one.
        Never raises: a defect is an HTTP 500 without content."""
        correlation = uuid.uuid4().hex
        try:
            return self._handle(head, peer, read_body, correlation)
        except Exception as error:  # noqa: BLE001 - fail closed
            self._log.emit(
                "error",
                "cli.internal-error",
                type(error).__name__,
                correlation,
                {"status": 500},
            )
            body = self._endpoint.protocol.internal(None, error)
            return responses.finish(Response(500, (), body, True))

    def _handle(
        self,
        head: RequestHead,
        peer: PeerFacts | None,
        read_body: ReadBody,
        correlation: str,
    ) -> Response | None:
        settings = self._settings
        # The one clock reading of the request (PK-ACC-043).
        request_time = self._clock.now()
        if peer is not None and not (
            peer.not_before <= request_time <= peer.not_after
        ):
            # The certificate of the connection is no longer valid:
            # the same outcome as a failed handshake (review F-02).
            late = request_time > peer.not_after
            self._log.emit(
                WARNING,
                CERTIFICATE_REJECTED,
                self._messages[CERTIFICATE_REJECTED],
                correlation,
                {"reason": "expired" if late else "not-yet-valid"},
            )
            return None
        # 1. Origin.
        origins = head.values(checks.ORIGIN_HEADER)
        if not checks.origin_allowed(origins, settings.allowed_origins):
            return self._reject(
                "security.origin-rejected",
                correlation,
                close=True,
                origin=origins[0][:MAX_ORIGIN],
            )
        # 2. A credential in the URL.
        if checks.credential_in_url(head.target):
            return self._reject(
                "security.credential-in-url", correlation, close=True
            )
        # 3. A session header.
        if checks.has_session([name for name, _ in head.headers]):
            return self._reject(
                "security.session-rejected", correlation, close=True
            )
        # 4. Path and method.
        route = routes.route(head.method, head.target, settings)
        if route.kind == routes.UNKNOWN:
            return self._reject("access.unknown-path", correlation, close=True)
        if route.kind == routes.METHOD:
            return self._reject(
                "security.method-not-allowed",
                correlation,
                (("Allow", route.allow),),
                close=True,
            )
        if route.kind == routes.HEALTH:
            return responses.finish(responses.health(self._health.state()))
        if route.kind == routes.METADATA:
            body = responses.encode(routes.metadata_document(settings))
            return responses.finish(Response(200, (), body))
        # 5. and 6. Authentication, with the request time.
        facts = proxy.strip(head.headers, peer, settings)
        authenticators = self._authenticators
        if self._proxy is not None and proxy.is_proxy(peer, settings):
            # A connection of a configured proxy carries the identity
            # the proxy asserts and no other: invalid identity headers
            # reject the request, and neither the certificate's own
            # subject nor another credential on the connection is an
            # identity (interim reading of verification round 1,
            # V-08; stricter than the chain of PK-ACC-035).
            authenticators = (self._proxy,)
        outcome = chain.authenticate(
            authenticators, facts, request_time, settings.anonymous
        )
        if isinstance(outcome, chain.Rejected):
            challenge = responses.challenge(
                routes.metadata_url(settings), oidc.presented(facts)
            )
            headers = (("WWW-Authenticate", challenge),) if challenge else ()
            return self._reject(
                UNAUTHENTICATED,
                correlation,
                headers,
                close=True,
                reason=outcome.reason,
            )
        principal = outcome.principal
        # 7. Limits: all checked, then all counted (baseline N-14).
        problem = self._static_problem(head)
        admitted = self._limiter.admit(
            limit_identity(principal), count=problem is None
        )
        if isinstance(admitted, limits.Over):
            return self._over(admitted, principal, correlation)
        if problem is not None:
            return problem
        return self._serve(
            head, read_body, principal, admitted, request_time, correlation
        )

    def _over(
        self, over: limits.Over, principal: Principal, correlation: str
    ) -> Response:
        retry = (("Retry-After", str(over.retry_after)),)
        if over.code == limits.CONCURRENCY_LIMIT:
            body = self._limit_error(
                None,
                CONCURRENCY_LIMIT,
                CONCURRENCY,
                "mcp.max-concurrent-requests",
                self._settings.max_concurrent,
            )
            return responses.finish(Response(503, retry, body, True))
        return self._reject(
            over.code,
            correlation,
            retry,
            close=True,
            principal=principal.to_json(),
        )

    def _timeout(self, identifier: Any) -> Response:
        body = self._limit_error(
            identifier,
            REQUEST_TIMEOUT,
            TIMEOUT,
            "mcp.request-timeout-seconds",
            self._settings.request_timeout,
        )
        return responses.finish(Response(200, (), body, True))

    def _serve(
        self,
        head: RequestHead,
        read_body: ReadBody,
        principal: Principal,
        ticket: limits.Ticket,
        request_time: float,
        correlation: str,
    ) -> Response:
        """Steps 8 to 10: the body under the request deadline, the
        endpoint, the answer. The request is in progress from the end
        of its head (baseline E-02)."""
        limiter = self._limiter
        settings = self._settings
        deadline = head.received + settings.request_timeout
        handed_over = False
        try:
            body = read_body(settings.max_request_bytes, deadline)
            if body is BodyFailure.TOO_LARGE:
                limiter.refund(ticket)
                return self._too_large()
            if body is BodyFailure.TIMEOUT:
                # An accepted request that ran out of time stays
                # counted (review F-14).
                return self._timeout(None)
            if isinstance(body, BodyFailure):
                limiter.refund(ticket)
                return self.malformed(correlation)
            endpoint = self._endpoint
            received = endpoint.receive(body)
            if received is None:
                # A notification or a client response: no effect, in
                # particular no cancellation across requests (F-03).
                return responses.finish(Response(202))
            if isinstance(received, bytes):
                status = responses.rpc_status(
                    getattr(received, "rpc_code", None),
                    getattr(received, "diagnostic", None),
                )
                if 400 <= status < 500:
                    limiter.refund(ticket)
                return responses.finish(Response(status, (), bytes(received)))
            if received.id is None:
                return responses.finish(Response(202))
            token = CancelToken()

            def work() -> bytes:
                return endpoint.execute(
                    received, principal, token, request_time, correlation
                )

            handed_over = True
            finished, reply = self._runner.run(
                work, deadline, lambda: limiter.release(ticket)
            )
            if not finished:
                token.cancel()
                return self._timeout(received.id)
            status = responses.rpc_status(
                getattr(reply, "rpc_code", None),
                getattr(reply, "diagnostic", None),
            )
            return responses.finish(Response(status, (), bytes(reply)))
        finally:
            if not handed_over:
                limiter.release(ticket)
