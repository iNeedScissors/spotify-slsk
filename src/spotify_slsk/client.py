"""Tiny client for the Nicotine+ REST API plugin (palaueb/api-nicotine-plus)."""
import json
import urllib.request


class Client:
    def __init__(self, base="http://127.0.0.1:12339", token=""):
        self.base = base.rstrip("/")
        self.token = token

    def call(self, method, path, body=None):
        req = urllib.request.Request(
            self.base + path, method=method,
            data=json.dumps(body).encode() if body is not None else None,
            headers={"Content-Type": "application/json", "X-API-Token": self.token})
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.load(r)
