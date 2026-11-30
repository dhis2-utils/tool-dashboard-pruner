"""Minimal DHIS2 Web API client for the e2e suite (Python standard library only).

Configured from the environment, with no defaults (see e2e/README.md):
    DHIS2_URL    instance base URL, no trailing slash
    DHIS2_USER   a user with the ALL authority
    DHIS2_PASS   that user's password
"""

import base64
import json
import os
import random
import string
import time
import urllib.error
import urllib.parse
import urllib.request

BASE_URL = os.environ["DHIS2_URL"].rstrip("/")
USER = os.environ["DHIS2_USER"]
PASSWORD = os.environ["DHIS2_PASS"]
JSON_TYPE = "application/json"
UID_CHARS = string.ascii_letters + string.digits


def new_uid():
    """A DHIS2 UID: a letter followed by ten letters or digits."""
    return random.choice(string.ascii_letters) + "".join(random.choices(UID_CHARS, k=10))


def _auth_header(user, password):
    token = base64.b64encode(f"{user}:{password}".encode()).decode()
    return "Basic " + token


def request(method, path, body=None, user=USER, password=PASSWORD):
    """Return (status, parsed JSON body or None). Never raises on HTTP errors."""
    data = json.dumps(body).encode() if body is not None else None
    url = f"{BASE_URL}/api/" + urllib.parse.quote(path, safe="/?&=:,[]*!-_.~")
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", _auth_header(user, password))
    req.add_header("Accept", JSON_TYPE)
    if data is not None:
        req.add_header("Content-Type", JSON_TYPE)
    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            raw = resp.read()
            return resp.status, _parse(raw)
    except urllib.error.HTTPError as err:
        return err.code, _parse(err.read())


def _parse(raw):
    try:
        return json.loads(raw) if raw else None
    except ValueError:
        return None


def get(path, **kwargs):
    return request("GET", path, **kwargs)


def post(path, body, **kwargs):
    return request("POST", path, body, **kwargs)


def put(path, body, **kwargs):
    return request("PUT", path, body, **kwargs)


def delete(path, **kwargs):
    return request("DELETE", path, **kwargs)


def server_version():
    _, info = get("system/info?fields=version")
    return info["version"]


def server_minor():
    return int(server_version().split(".")[1].split("-")[0])


def dashboard_exists(uid):
    status, _ = get(f"dashboards/{uid}?fields=id")
    return status == 200


def run_check(code, timeout_s=180):
    """Run an integrity check on the server and return its fresh issues list."""
    _, before = get(f"dataIntegrity/details?checks={code}")
    previous_start = ((before or {}).get(code) or {}).get("startTime")
    post(f"dataIntegrity/details?checks={code}", None)
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        time.sleep(1)
        _, result = get(f"dataIntegrity/details?checks={code}")
        details = (result or {}).get(code)
        if details and details.get("finishedTime") and details.get("startTime") != previous_start:
            return details["issues"]
    raise TimeoutError(f"Integrity check {code} did not finish")


def upload_app(zip_path):
    """Install an app zip (multipart POST /api/apps). Returns the HTTP status."""
    boundary = "e2e" + new_uid()
    with open(zip_path, "rb") as handle:
        content = handle.read()
    name = os.path.basename(zip_path)
    body = (
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; "
        f"filename=\"{name}\"\r\nContent-Type: application/zip\r\n\r\n"
    ).encode() + content + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(f"{BASE_URL}/api/apps", data=body, method="POST")
    req.add_header("Authorization", _auth_header(USER, PASSWORD))
    req.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")
    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            return resp.status
    except urllib.error.HTTPError as err:
        return err.code


def session_cookie(user=USER, password=PASSWORD):
    """Authenticated session cookie via Basic-auth GET /api/me (works on 2.40+)."""
    req = urllib.request.Request(f"{BASE_URL}/api/me")
    req.add_header("Authorization", _auth_header(user, password))
    with urllib.request.urlopen(req, timeout=60) as resp:
        for header in resp.headers.get_all("Set-Cookie") or []:
            name, _, value = header.split(";", 1)[0].partition("=")
            if "JSESSIONID" in name:
                return name.strip(), value.strip()
    raise RuntimeError("No JSESSIONID returned from /api/me")
