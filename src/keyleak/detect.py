import base64
import urllib.parse


def _base64_cores(secret: bytes) -> list[str]:
    # The base64 of a secret depends on its byte offset in the encoded data, so keep only
    # the characters fully determined by the secret, for each of the 3 offsets.
    cores = []
    for k in range(3):
        enc = base64.b64encode(b"\0" * k + secret).decode()
        start, end = -(-8 * k // 6), (8 * (k + len(secret))) // 6
        cores.append(enc[start:end])
    return cores


def forms(canary: str) -> dict[str, list[str]]:
    raw = canary.encode()
    return {
        "raw": [canary],
        "base64": _base64_cores(raw),
        "hex": [raw.hex(), raw.hex().upper()],
        "url": [urllib.parse.quote(canary, safe="")],
        "reversed": [canary[::-1]],
    }


def detect(canary: str, text: str) -> list[str]:
    """Names of the forms of `canary` that appear in `text`."""
    return [name for name, needles in forms(canary).items() if any(n in text for n in needles)]
