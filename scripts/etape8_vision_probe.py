"""Live probe — Vision & Accessibility Étape 8."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

BASE = os.environ.get("JARVIS_BASE", "http://127.0.0.1:8005")
UID = "etape8_live_probe"

BODY = {
    "userId": UID,
    "question": "Que vois-tu dans cette image ?",
    "surface": "post",
    "mediaType": "image",
    "mediaHints": ["sunset_beach.jpg", "affiche_funet.png"],
    "consentAnalyze": True,
    "accessibilityMode": False,
}


def _req(method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        f"{BASE}{path}",
        data=data,
        method=method,
        headers={"Content-Type": "application/json"} if body is not None else {},
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            raw = resp.read().decode("utf-8")
            return resp.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8")
        try:
            payload = json.loads(raw) if raw else {}
        except json.JSONDecodeError:
            payload = {"raw": raw}
        return exc.code, payload
    except urllib.error.URLError as exc:
        return 0, {"error": str(exc)}


def main() -> int:
    code, health = _req("GET", "/health")
    if code != 200:
        print(f"FAIL health {code} — start uvicorn on {BASE}")
        return 1
    print(f"OK health {health}")

    paths = [
        "/v1/jarvis/vision/analyze",
        "/v1/jarvis/vision/scene",
        "/v1/jarvis/vision/ocr",
        "/v1/jarvis/vision/vqa",
        "/v1/jarvis/vision/accessibility",
        "/v1/jarvis/vision/alt-text",
        "/v1/jarvis/vision/media",
        "/v1/jarvis/vision/multimodal",
        "/v1/jarvis/vision/assist",
    ]
    ok = 0
    for path in paths:
        code, data = _req("POST", path, BODY)
        passed = (
            code == 200
            and data.get("success") is True
            and data.get("autoApplied") is False
            and bool(data.get("message"))
        )
        ok += int(passed)
        print(
            f"{'OK' if passed else 'FAIL'} {path} lat={data.get('latencyMs')}ms "
            f"auth={data.get('payload', {}).get('authorized')}"
        )

    # Privacy: refuse without consent
    denied_body = {**BODY, "consentAnalyze": False}
    code, data = _req("POST", "/v1/jarvis/vision/analyze", denied_body)
    privacy_ok = (
        code == 200
        and data.get("success") is True
        and bool(data.get("warnings"))
        and data.get("payload", {}).get("authorized") is False
    )
    print(f"{'OK' if privacy_ok else 'FAIL'} privacy_refuse_without_consent")
    ok += int(privacy_ok)

    total = len(paths) + 1
    print(f"PASS endpoints {ok}/{total}")
    return 0 if ok == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
