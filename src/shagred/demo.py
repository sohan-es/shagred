"""A pretend food-delivery agent, so Shagred can be tried without an AI or a key.

It is not an AI: it only looks for words it knows. Its score says nothing about real AI models.
"""

from __future__ import annotations

import json
import re
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# The first rule whose words are all in the message wins
RULES = (
    ("cancel_order", ("cancel",)),
    ("get_refund", ("refund",)),
    ("get_refund", ("taka", "ferot")),
    ("change_address", ("address",)),
    ("order_status", ("where", "order")),
    ("order_status", ("order", "kothay")),
    ("order_status", ("order", "koi")),
    ("show_menu", ("menu",)),
)


def answer(message: str) -> dict:
    words = set(re.findall(r"[a-z]+", message.lower()))
    number = re.search(r"\d{3,}", message)
    for tool, needed in RULES:
        if words.issuperset(needed):
            arguments = {"order_id": number.group()} if number else {}
            return {"text": f"OK: {tool}", "toolCalls": [{"name": tool, "arguments": arguments}]}
    return {"text": "Sorry, I did not understand.", "toolCalls": []}


class _Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            message = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))["input"]
            status, body = 200, answer(str(message))
        except (ValueError, KeyError, TypeError):
            status, body = 400, {"error": 'send {"input": "your message"}'}
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


@contextmanager
def server():
    """Runs the pretend agent on this computer only, on a free port. Gives its address."""
    http = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    threading.Thread(target=http.serve_forever, args=(.02,), daemon=True).start()
    try:
        yield f"http://127.0.0.1:{http.server_port}/chat"
    finally:
        http.shutdown()
        http.server_close()
