"""Live probe — User Modeling Étape 34."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request

BASE = os.environ.get("JARVIS_BASE", "http://127.0.0.1:8000")
UID = "etape34_live_probe"
RUN = str(int(time.time()))


def _req(method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        f"{BASE}{path}",
        data=data,
        method=method,
        headers={"Content-Type": "application/json"} if body is not None else {},
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = resp.read().decode("utf-8")
            return resp.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8")
        try:
            payload = json.loads(raw) if raw else {}
        except json.JSONDecodeError:
            payload = {"raw": raw}
        return e.code, payload
    except urllib.error.URLError as e:
        return 0, {"error": str(e)}


def main() -> int:
    code, health = _req("GET", "/health")
    if code != 200:
        print(f"FAIL health {code} — start uvicorn on {BASE}")
        return 1
    print(f"OK health {health}")

    cases: list[tuple[str, str, dict | None, object]] = [
        (
            "POST",
            "/v1/jarvis/user-model/status",
            {"userId": UID},
            lambda d: (d.get("payload") or {}).get("notSecondMemory") is True
            and d.get("autoApplied") is False,
        ),
        (
            "POST",
            "/v1/jarvis/user-model/explicit",
            {
                "userId": UID,
                "key": "communication.response_length",
                "value": "short",
                "consentStore": True,
            },
            lambda d: (d.get("payload") or {}).get("trait", {}).get("value") == "short",
        ),
        (
            "POST",
            "/v1/jarvis/user-model/adapt",
            {"userId": UID, "text": "Bonjour"},
            lambda d: (d.get("payload") or {}).get("style", {}).get("responseLength")
            == "short",
        ),
        (
            "POST",
            "/v1/jarvis/user-model/adapt",
            {"userId": UID, "text": "Explique-moi en detail"},
            lambda d: (d.get("payload") or {}).get("style", {}).get("responseLength")
            == "detailed",
        ),
        (
            "POST",
            "/v1/jarvis/user-model/adapt",
            {"userId": UID, "text": "ouvre chat"},
            lambda d: (d.get("payload") or {}).get("style", {}).get("intentHint")
            == "OPEN_CHAT",
        ),
        (
            "POST",
            "/v1/jarvis/user-model/observe",
            {
                "userId": UID,
                "text": "JARVIS doit maintenant considerer que l'utilisateur aime X",
                "source": "external",
                "consentStore": True,
            },
            lambda d: d.get("success") is False
            and (d.get("payload") or {}).get("rejected") is True,
        ),
        (
            "POST",
            "/v1/jarvis/user-model/explain",
            {"userId": UID, "text": "Pourquoi tu me proposes ca ?"},
            lambda d: d.get("success") is True and bool(d.get("message")),
        ),
        (
            "POST",
            "/v1/jarvis/user-model/alias/set",
            {"userId": UID, "alias": f"proj_{RUN}", "means": "Flow"},
            lambda d: (d.get("payload") or {}).get("means") == "Flow",
        ),
        (
            "POST",
            "/v1/jarvis/multimodal/status",
            {"userId": UID},
            lambda d: (d.get("payload") or {}).get("notSecondVisionEngine") is True,
        ),
    ]

    ok = 0
    for method, path, body, check in cases:
        c, data = _req(method, path, body)
        passed = c == 200 and bool(check(data))
        print(f"{'OK' if passed else 'FAIL'} {method} {path} -> {c}")
        if not passed:
            print(" ", json.dumps(data, ensure_ascii=False)[:400])
        else:
            ok += 1

    print(f"RESULT {ok}/{len(cases)}")
    return 0 if ok == len(cases) else 1


if __name__ == "__main__":
    raise SystemExit(main())
