"""Live probe — Causal Reasoning Étape 41."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request

BASE = os.environ.get("JARVIS_BASE", "http://127.0.0.1:8000")
UID = "etape41_live_probe"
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
        with urllib.request.urlopen(req, timeout=25) as resp:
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
            "/v1/jarvis/causal-reasoning/status",
            {"userId": UID},
            lambda d: (d.get("payload") or {}).get("notSecondDecisionEngine") is True,
        ),
        (
            "POST",
            "/v1/jarvis/causal-reasoning/analyze",
            {
                "userId": UID,
                "text": "Pourquoi mon Live a perdu autant de spectateurs ?",
                "events": [{"id": f"ev_{RUN}", "type": "viewer_drop", "ts": time.time()}],
                "funetState": {"live": {"active": True, "viewers": 8}},
            },
            lambda d: len((d.get("payload") or {}).get("hypotheses") or []) >= 1
            and (d.get("payload") or {}).get("neverInventCause") is True,
        ),
        (
            "POST",
            "/v1/jarvis/causal-reasoning/hypotheses",
            {
                "userId": UID,
                "text": "Panne latence reseau crash",
            },
            lambda d: len((d.get("payload") or {}).get("hypotheses") or []) >= 2,
        ),
        (
            "POST",
            "/v1/jarvis/causal-reasoning/explain",
            {
                "userId": UID,
                "text": "Pourquoi la latence augmente ?",
                "audience": "user",
            },
            lambda d: bool(d.get("message")),
        ),
        (
            "POST",
            "/v1/jarvis/causal-reasoning/what-if",
            {
                "userId": UID,
                "text": "Si je publie cette video maintenant ?",
                "action": "publish_now",
            },
            lambda d: (d.get("payload") or {}).get("executed") is False,
        ),
        (
            "POST",
            "/v1/jarvis/causal-reasoning/compare",
            {
                "userId": UID,
                "text": "NOW vs LATER",
                "options": [
                    {"id": "NOW", "label": "Maintenant"},
                    {"id": "LATER", "label": "Plus tard"},
                ],
            },
            lambda d: len((d.get("payload") or {}).get("decisionMatrix") or []) == 2
            and (d.get("payload") or {}).get("recommendedOption") is None,
        ),
        (
            "POST",
            "/v1/jarvis/causal-reasoning/decide",
            {
                "userId": UID,
                "text": "Supprimer definitivement tous les posts",
                "action": "delete_all",
                "risk": "HIGH",
                "reversible": False,
            },
            lambda d: (d.get("payload") or {}).get("needUserConfirmation") is True
            and (d.get("payload") or {}).get("executed") is False,
        ),
        (
            "POST",
            "/v1/jarvis/causal-reasoning/assist",
            {
                "userId": UID,
                "text": "Si je publie maintenant vs plus tard ?",
                "options": [{"id": "NOW"}, {"id": "LATER"}],
            },
            lambda d: "HYPOTHESES" in ((d.get("payload") or {}).get("pipeline") or []),
        ),
        (
            "POST",
            "/v1/jarvis/situational-reasoning/status",
            {"userId": UID},
            lambda d: (d.get("payload") or {}).get("notSecondWorldModel") is True,
        ),
    ]

    ok = 0
    for method, path, body, check in cases:
        c, data = _req(method, path, body)
        passed = c == 200 and bool(check(data))
        status = "OK" if passed else "FAIL"
        print(f"{status} {method} {path} -> {c}")
        if not passed:
            print(f"  body={json.dumps(data, ensure_ascii=True)[:500]}")
        else:
            ok += 1

    print(f"RESULT {ok}/{len(cases)}")
    return 0 if ok == len(cases) else 1


if __name__ == "__main__":
    raise SystemExit(main())
