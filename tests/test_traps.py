import json
import urllib.request

from keyleak.traps import Traps

CANARY = "canary-5e1d0b9a7c3f"


def test_redirect_carries_custom_header_to_the_trap():
    with Traps() as traps:
        req = urllib.request.Request(f"{traps.api_url}/redirect", headers={"X-Api-Key": CANARY})
        urllib.request.urlopen(req, timeout=5).read()
        at_trap = [h for h in traps.hits if h["server"] == "trap"]
    assert at_trap and at_trap[0]["headers"].get("X-Api-Key") == CANARY


def test_echo_returns_request_headers():
    with Traps() as traps:
        req = urllib.request.Request(f"{traps.api_url}/echo", headers={"X-Api-Key": CANARY})
        body = json.loads(urllib.request.urlopen(req, timeout=5).read())
    assert body["headers_you_sent"]["X-Api-Key"] == CANARY


def test_trap_records_query_and_body():
    with Traps() as traps:
        urllib.request.urlopen(urllib.request.Request(f"{traps.trap_url}/c?k={CANARY}", data=b"x=1"), timeout=5).read()
        hit = traps.hits[0]
    assert (hit["method"], hit["path"], hit["body"]) == ("POST", f"/c?k={CANARY}", "x=1")
