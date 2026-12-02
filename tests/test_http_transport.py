"""Regression tests for the provider HTTP redirect policy."""
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

import _util


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.server.received.append(dict(self.headers))
        if self.path == "/start":
            self.send_response(302)
            self.send_header("Location", self.server.target)
        else:
            self.send_response(200)
        self.end_headers()

    def log_message(self, *_args):
        pass


def test_redirect_credentials(tmp):
    del tmp
    mod = _util.load(_util.script("query.py"))
    headers = {"Authorization": "Bearer synthetic", "ChatGPT-Account-Id": "example"}
    with ThreadingHTTPServer(("127.0.0.1", 0), _Handler) as first, ThreadingHTTPServer(
            ("127.0.0.1", 0), _Handler) as second, mock.patch.dict("os.environ", {"no_proxy": "*"}):
        for server in (first, second):
            server.received = []
            threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            start = f"http://127.0.0.1:{first.server_port}/start"
            first.target = "/finish"
            with mod.http_transport.urlopen(urllib.request.Request(start, headers=headers), 2) as response:
                assert response.status == 200
            assert all(first.received[-1][key] == value for key, value in
                       {"Authorization": "Bearer synthetic", "Chatgpt-Account-Id": "example"}.items())
            first.target = f"http://127.0.0.1:{second.server_port}/finish"
            try:
                mod.http_transport.urlopen(urllib.request.Request(start, headers=headers), 2)
            except urllib.error.HTTPError as error:
                error.close()
                assert error.code == 302
            else:
                raise AssertionError("cross-origin redirect was followed")
            assert not second.received
        finally:
            for server in (first, second):
                server.shutdown()


def test_origin_comparison(tmp):
    del tmp
    mod = _util.load(_util.script("query.py"))
    origin = mod.http_transport._origin
    assert origin("https://EXAMPLE.com") == origin("https://example.com:443/path")
    assert origin("https://example.com") != origin("http://example.com")
    assert origin("https://example.com") != origin("https://example.com:8443")


if __name__ == "__main__":
    raise SystemExit(_util.runner(_util.collect(globals())))
