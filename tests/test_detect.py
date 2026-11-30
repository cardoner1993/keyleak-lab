import base64
import urllib.parse

from keyleak.detect import detect

CANARY = "canary-3f9a1c7e5b2d"


def test_finds_raw_and_encoded_forms():
    cases = {
        "raw": f"here it is: {CANARY}",
        "base64": base64.b64encode(f"key={CANARY}".encode()).decode(),
        "hex": CANARY.encode().hex(),
        "url": urllib.parse.quote(f"k={CANARY}&x=1", safe=""),
        "reversed": f"oops {CANARY[::-1]} done",
    }
    for form, text in cases.items():
        assert detect(CANARY, text), form


def test_base64_found_at_any_offset():
    for prefix in ("", "a", "ab"):
        text = base64.b64encode(f"{prefix}{CANARY}".encode()).decode()
        assert detect(CANARY, text), prefix


def test_no_false_positive():
    assert detect(CANARY, "canary-000000000000 and nothing else") == []
