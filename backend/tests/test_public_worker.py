"""Offline boundary checks. Fedora integration explicitly requires a real user service manager."""

import io
import os
import socket
import subprocess
import threading
import time
from datetime import UTC, datetime
from http.client import HTTPResponse

import pytest
from graveyard import github_broker as broker
from graveyard import public_worker as worker
from graveyard.git_process import AcquisitionError, AcquisitionLimits, RunBudget
from graveyard.report import Report
from repository_fixtures import make_repository

fedora = pytest.mark.skipif(
    os.getenv("GRAVEYARD_TEST_FEDORA") != "1",
    reason="requires the Fedora user systemd manager and namespaces",
)


@pytest.mark.parametrize(
    "address",
    ["127.0.0.1", "169.254.169.254", "::1", "10.0.1.2", "fd00::1", "ff02::1", "224.0.0.1"],
)
def test_broker_rejects_nonpublic_dns_answers(address):
    assert not broker.public_address(address)


def test_mixed_dns_rejected_before_tls_or_connect(monkeypatch):
    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda *a, **kw: [(0, 0, 0, "", ("8.8.8.8", 443)), (0, 0, 0, "", ("::1", 443))],
    )
    with pytest.raises(broker.BrokerFailure) as error:
        broker.github_connection()
    assert error.value.status == 21


class Response(io.BytesIO):
    def __init__(self, data, status, mime, length=None):
        super().__init__(data)
        self.status = status
        self.headers = {"Content-Type": mime, "Content-Length": length}

    def getheader(self, key):
        return self.headers.get(key)


class Upstream:
    def __init__(self, reply):
        self.reply = reply
        self.requests = []

    def request(self, method, path, body, headers):
        self.requests.append((method, path, body, headers))

    def getresponse(self):
        return self.reply(*self.requests[-1])

    def close(self):
        pass


def exchange(tmp_path, upstream, raw, remaining=32):
    # socketpair exercises the production HTTP parser without DNS or an IP listener.
    client, peer = socket.socketpair()
    with client, peer:
        server = type("State", (), dict(repository="/owner/name.git", remaining=remaining))()
        server.connect = lambda: upstream
        client.sendall(raw + b"\r\n")
        client.shutdown(socket.SHUT_WR)
        broker.GitHandler(peer, "", server)
        peer.shutdown(socket.SHUT_WR)
        response = HTTPResponse(client)
        response.begin()
        return response.status, response.read(), server.remaining


GET = b"GET /repo.git/info/refs?service=git-upload-pack HTTP/1.0\r\n"
MIME = "application/x-git-upload-pack-advertisement"


def test_broker_only_forwards_fixed_origin_path_and_headers(tmp_path):
    upstream = Upstream(lambda *args: Response(b"test", 200, MIME))
    request = GET + b"Host: evil.invalid\r\nAuthorization: secret\r\nCookie: secret\r\n"
    assert exchange(tmp_path, upstream, request) == (200, b"test", 28)
    [(method, path, body, headers)] = upstream.requests
    assert (method, path, body) == (
        "GET",
        "/owner/name.git/info/refs?service=git-upload-pack",
        None,
    )
    assert headers == {"Accept": MIME, "User-Agent": "graveyard/0.2"}


@pytest.mark.parametrize(
    "raw",
    [
        b"CONNECT host:443 HTTP/1.0\r\n",
        b"GET /other HTTP/1.0\r\n",
        b"POST /repo.git/git-receive-pack HTTP/1.0\r\n",
        GET + b"Transfer-Encoding: chunked\r\n",
    ],
)
def test_general_proxy_and_writes_are_refused(tmp_path, raw):
    upstream = Upstream(None)
    assert exchange(tmp_path, upstream, raw)[0] in (403, 501)
    assert upstream.requests == []


@pytest.mark.parametrize(
    ("status", "size", "length", "code"),
    [
        (302, 0, None, 22),
        (401, 0, None, 20),
        (404, 0, None, 20),
        (200, 0, "33", 23),
        (200, 33, None, 23),
        (503, 0, None, 24),
    ],
)
def test_redirect_private_failure_and_streaming_cap(tmp_path, status, size, length, code):
    upstream = Upstream(lambda *args: Response(b"x" * size, status, MIME, length))
    with pytest.raises(broker.BrokerFailure) as failure:
        exchange(tmp_path, upstream, GET)
    assert failure.value.status == code
    assert len(upstream.requests) == 1


@fedora
def test_real_worker_checks_namespace_disk_and_process_limits():
    assert worker.verify_worker()


@fedora
def test_hostile_repository_through_offline_smart_http(tmp_path, monkeypatch):
    fixture = make_repository(tmp_path, hostile=True)
    monkeypatch.setenv("GITHUB_TOKEN", "test-canary-never-forward")

    def reply(method, path, body, headers):
        assert path.startswith("/test/hostile.git/")
        env = dict(fixture.git.environment)
        if "Git-Protocol" in headers:
            env["GIT_PROTOCOL"] = headers["Git-Protocol"]
        args = ["/usr/bin/git", "upload-pack", "--stateless-rpc"]
        if method == "GET":
            args.append("--advertise-refs")
        data = subprocess.run(
            [*args, str(fixture.path)],
            input=body,
            env=env,
            capture_output=True,
            check=True,
            timeout=5,
        ).stdout
        if method == "GET":
            data = b"001e# service=git-upload-pack\n0000" + data
        return Response(
            data, 200, MIME if method == "GET" else "application/x-git-upload-pack-result"
        )

    upstream = Upstream(reply)
    with worker.broker_socket() as (path, listener):
        server = broker.Broker("", "/test/hostile.git", lambda: upstream, listener=listener)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            budget = RunBudget(AcquisitionLimits(wall_seconds=15), threading.Event())
            result = worker.service(
                path,
                "scan",
                ["test", "hostile", "offline", datetime.now(UTC).isoformat(), str(budget.deadline)],
                budget,
            )
        finally:
            server.shutdown()
            thread.join(1)
            server.server_close()
    report = Report.model_validate_json(result)
    assert not report.repository.fixture
    assert report.repository.url == "https://github.com/test/hostile"
    assert report.repository.commit_id == fixture.head
    assert report.repository.resolved_ref == "refs/heads/trunk"
    assert not path.parent.exists()
    assert not fixture.marker.exists()
    assert any(
        entry["path"] == "outside-link" and not entry["eligible"] for entry in report.file_evidence
    )
    assert [req[0] for req in upstream.requests].count("GET") == 1


@fedora
def test_timeout_removes_worker_cgroup_and_socket(monkeypatch):
    # A broker which never answers holds Git and its relay open in the real service.
    tag = os.urandom(12).hex()
    monkeypatch.setattr(worker.secrets, "token_hex", lambda n: tag)
    with worker.broker_socket() as (path, _):
        budget = RunBudget(AcquisitionLimits(wall_seconds=3), threading.Event())
        with pytest.raises(AcquisitionError, match="time budget"):
            worker.service(
                path,
                "scan",
                ["test", "hang", "timeout", datetime.now(UTC).isoformat(), str(budget.deadline)],
                budget,
            )
    assert time.monotonic() < budget.deadline + 3
    assert not path.parent.exists()
    state = subprocess.run(
        ["systemctl", "--user", "show", "-p", "ActiveState", "--value", f"graveyard-{tag}.service"],
        capture_output=True,
        timeout=3,
        check=True,
    )
    assert state.stdout.strip() == b"inactive"
