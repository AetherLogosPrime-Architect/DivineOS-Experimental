"""A small, hard-deadlined ask of the local model (2026-12-11).

The gate that stops a reply cannot wait on a model: a slow or cold read must cost exactly what no model costs,
which is nothing. So ask() returns None past its deadline and on every failure, and never raises.
"""

from __future__ import annotations

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

from divineos.core import local_yes_no


def _serve(delay: float, reply: str):
    """A one-shot local server standing in for the model: waits `delay`, then answers `reply`."""

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):  # noqa: N802
            self.rfile.read(int(self.headers.get("Content-Length", 0)))
            time.sleep(delay)
            body = json.dumps({"response": reply}).encode()
            try:
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            except OSError:
                pass

        def log_message(self, *args):  # silence
            return

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_port}/api/generate"


CONF = {"model": "test-model", "num_ctx": 512, "keep_alive": "1m"}


def test_a_quick_answer_comes_back() -> None:
    server, url = _serve(0.0, "NOT")
    try:
        assert local_yes_no.ask("q", deadline=2.0, conf=CONF, url=url) == "NOT"
    finally:
        server.shutdown()


def test_a_slow_answer_is_none_and_costs_about_the_deadline() -> None:
    server, url = _serve(3.0, "NOT")
    try:
        started = time.time()
        assert local_yes_no.ask("q", deadline=0.4, conf=CONF, url=url) is None
        assert time.time() - started < 1.5, "the deadline is a hard cost ceiling, not a suggestion"
    finally:
        server.shutdown()


def test_a_server_that_is_not_there_is_none_and_never_raises() -> None:
    assert (
        local_yes_no.ask("q", deadline=0.5, conf=CONF, url="http://127.0.0.1:9/api/generate")
        is None
    )


def test_missing_settings_is_none_and_never_raises() -> None:
    assert (
        local_yes_no.ask("q", deadline=0.5, conf={}, url="http://127.0.0.1:9/api/generate") is None
    )


def test_a_garbled_reply_is_none() -> None:
    class Bad(BaseHTTPRequestHandler):
        def do_POST(self):  # noqa: N802
            self.rfile.read(int(self.headers.get("Content-Length", 0)))
            body = b"not json at all"
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            return

    server = HTTPServer(("127.0.0.1", 0), Bad)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        url = f"http://127.0.0.1:{server.server_port}/api/generate"
        assert local_yes_no.ask("q", deadline=1.0, conf=CONF, url=url) is None
    finally:
        server.shutdown()
