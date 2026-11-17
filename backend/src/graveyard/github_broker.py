"""Credential-free smart HTTP broker. Only the parent supplies the GitHub identity."""

import http.client
import ipaddress
import re
import resource
import signal
import socket
import socketserver
import ssl
import sys
from http.server import BaseHTTPRequestHandler

TRANSFER_BYTES = 32 * 1024 * 1024
CA_BUNDLE = "/etc/pki/ca-trust/extracted/pem/tls-ca-bundle.pem"
REQUEST_BYTES = 128 * 1024
ERROR_CODES = {
    20: "public_unavailable",
    21: "network_failed",
    22: "redirect_refused",
    23: "transfer_limit",
    24: "git_acquisition_failed",
}


class BrokerFailure(Exception):
    def __init__(self, status):
        self.status = status


def github_connection():
    # Pin the actual connect address. TLS still authenticates github.com using Fedora's CA set.
    addresses = socket.getaddrinfo("github.com", 443, type=socket.SOCK_STREAM)
    if not addresses or not all(public_address(item[4][0]) for item in addresses):
        raise BrokerFailure(21)
    connection = http.client.HTTPSConnection(
        "github.com",
        timeout=10,
        context=ssl.create_default_context(cafile=CA_BUNDLE),
    )
    address = addresses[0][4]
    connection._create_connection = lambda *_: socket.create_connection(address[:2], timeout=10)
    return connection


def public_address(raw):
    address = ipaddress.ip_address(raw)
    return address.is_global and not address.is_multicast and not address.is_reserved


class GitHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        self.forward()

    def do_POST(self):
        self.forward()

    def forward(self):
        server = self.server
        discovery = self.command == "GET"
        suffix = "/info/refs?service=git-upload-pack" if discovery else "/git-upload-pack"
        request_type = "application/x-git-upload-pack-request"
        response_type = "application/x-git-upload-pack-" + (
            "advertisement" if discovery else "result"
        )
        sizes = self.headers.get_all("Content-Length", [])
        if (
            self.path != "/repo.git" + suffix
            or self.headers.get("Transfer-Encoding")
            or self.headers.get("Content-Encoding")
            or len(sizes) > 1
            or (sizes and not re.fullmatch(r"[0-9]{1,8}", sizes[0]))
            or (not discovery and (not sizes or self.headers.get("Content-Type") != request_type))
        ):
            self.send_error(403)
            return
        size = int(sizes[0]) if sizes else 0
        if size > REQUEST_BYTES or (discovery and size):
            self.send_error(413)
            return
        body = self.rfile.read(size)
        if len(body) != size:
            raise BrokerFailure(24)
        headers = {"Accept": response_type, "User-Agent": "graveyard/0.2"}
        if self.headers.get("Git-Protocol") == "version=2":
            headers["Git-Protocol"] = "version=2"
        if not discovery:
            headers["Content-Type"] = request_type
        connection = server.connect()
        try:
            connection.request(
                self.command, server.repository + suffix, None if discovery else body, headers
            )
            response = connection.getresponse()
            if response.status in (401, 403, 404, 410):
                raise BrokerFailure(20)
            if 300 <= response.status < 400:
                raise BrokerFailure(22)
            if response.status != 200 or response.getheader("Content-Type") != response_type:
                raise BrokerFailure(24)
            length = response.getheader("Content-Length")
            if length is not None:
                if not re.fullmatch(r"[0-9]{1,20}", length):
                    raise BrokerFailure(24)
                if int(length) > server.remaining:
                    raise BrokerFailure(23)
            self.send_response(200)
            self.send_header("Content-Type", response_type)
            if length is not None:
                self.send_header("Content-Length", length)
            self.end_headers()
            while True:
                chunk = response.read(min(65536, server.remaining + 1))
                if not chunk:
                    break
                if len(chunk) > server.remaining:
                    raise BrokerFailure(23)
                server.remaining -= len(chunk)
                self.wfile.write(chunk)
        finally:
            connection.close()


class Broker(socketserver.UnixStreamServer):
    # A single client at a time, one scan, one fixed repository, no proxy or credential store.
    def __init__(self, path, repository, connect=github_connection, *, listener=None):
        super().__init__(path, GitHandler, bind_and_activate=listener is None)
        if listener is not None:
            self.socket.close()
            self.socket = listener
        self.repository = repository
        self.connect = connect
        self.remaining = TRANSFER_BYTES
        self.failure = 0

    def get_request(self):
        conn, address = super().get_request()
        conn.settimeout(10)
        return conn, address

    def handle_error(self, request, client_address):
        error = sys.exception()
        self.failure = error.status if isinstance(error, BrokerFailure) else 21


def serve(server):
    with server:
        for _ in range(16):
            server.handle_request()
            if server.failure:
                return server.failure
    return 24


if __name__ == "__main__":
    # Inherit the parent's listening Unix socket. No TCP listener on the host.
    from graveyard.repository_acquisition import RepositoryIdentity

    signal.alarm(120)
    resource.setrlimit(resource.RLIMIT_AS, (192 * 1024**2, 192 * 1024**2))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    fd, owner, repo = sys.argv[1:]
    identity = RepositoryIdentity(f"https://github.com/{owner}/{repo}", owner, repo)
    listener = socket.socket(fileno=int(fd))
    server = Broker("", f"/{identity.owner}/{identity.repository}.git", listener=listener)
    sys.exit(serve(server))
