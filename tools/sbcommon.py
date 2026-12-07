"""Shared helpers for backup/restore: project env, DNS fallback, Supabase HTTP with the service key."""
import json, os, re, socket, subprocess, sys, urllib.error, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from common import load_env  # noqa: E402

_orig = socket.getaddrinfo


def _gai(host, *a, **k):
    try:
        return _orig(host, *a, **k)
    except socket.gaierror:  # some home routers fail on supabase.co: ask 8.8.8.8 (this process only)
        out = subprocess.run(["nslookup", host, "8.8.8.8"], capture_output=True, text=True).stdout
        ips = re.findall(r"Address(?:es)?:\s+([\d.]+)", out.split("Name:")[-1])
        if not ips:
            raise
        return _orig(ips[0], *a, **k)


socket.getaddrinfo = _gai
load_env()
URL = os.environ.get("SUPABASE_URL", "").rstrip("/")
KEY = os.environ.get("SUPABASE_SERVICE_KEY", "")
if not URL or not KEY:
    raise SystemExit("SUPABASE_URL / SUPABASE_SERVICE_KEY missing in .env")


def call(method, path, body=None, headers=None, raw=False):
    h = {"apikey": KEY, "Authorization": f"Bearer {KEY}"}
    data = body
    if body is not None and not isinstance(body, bytes):
        data = json.dumps(body).encode()
        h["Content-Type"] = "application/json"
    h.update(headers or {})
    req = urllib.request.Request(URL + path, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            out = r.read()
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{method} {path.split('?')[0]} -> HTTP {e.code}: {e.read().decode()[:300]}")
    return out if raw else (json.loads(out) if out else None)
