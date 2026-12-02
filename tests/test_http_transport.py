"""Exercise the actual provider GET path against two loopback origins."""
import threading
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import TestCase, mock

import _util


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.server.received.append(self.headers)
        self.send_response(302 if self.path == "/start" else 200)
        if self.path == "/start":
            self.send_header("Location", self.server.target)
        self.end_headers()
        if self.path != "/start":
            self.wfile.write(b"{}")

    def log_message(self, *_args):
        pass


def test_redirect_credentials(_tmp):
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
            assert mod._get(start, headers) == {}
            assert all(first.received[-1][key] == value for key, value in headers.items())
            first.target = f"http://127.0.0.1:{second.server_port}/finish"
            with TestCase().assertRaises(urllib.error.HTTPError) as caught:
                mod._get(start, headers)
            assert caught.exception.code == 302 and not second.received
            caught.exception.close()
        finally:
            for server in (first, second):
                server.shutdown()
    origin = mod.http_transport._origin
    assert origin("https://EXAMPLE.com") == origin("https://example.com:443/path")
    assert origin("https://example.com") != origin("http://example.com")
    assert origin("https://example.com") != origin("https://example.com:8443")


if __name__ == "__main__":
    raise SystemExit(_util.runner(_util.collect(globals())))
