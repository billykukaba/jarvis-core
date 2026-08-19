"""Live probe — Anticipation Étape 45."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request

BASE = os.environ.get("JARVIS_BASE", "http://127.0.0.1:8010")
UID = "etape45_live_probe"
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
        with urllib.request.urlopen(req, timeout=35) as resp:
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

    live_down = {
        "live": {
            "active": True,
            "viewers": 6,
            "history": [28, 22, 18, 12, 6],
            "dropOff": 8,
        }
    }

    cases: list[tuple[str, str, dict | None, object]] = [
        (
            "POST",
            "/v1/jarvis/anticipation/status",
            {"userId": UID},
            lambda d: (d.get("payload") or {}).get("notSecondPredictiveEngine") is True,
        ),
        (
            "POST",
            "/v1/jarvis/anticipation/trends",
            {"userId": UID, "funetState": live_down},
            lambda d: len((d.get("payload") or {}).get("trends") or []) >= 1,
        ),
        (
            "POST",
            "/v1/jarvis/anticipation/risks",
            {
                "userId": UID,
                "text": "rétention Live",
                "funetState": live_down,
            },
            lambda d: len((d.get("payload") or {}).get("risks") or []) >= 1
            and (d.get("payload") or {}).get("predictionIsNotCertainty") is True,
        ),
        (
            "POST",
            "/v1/jarvis/anticipation/opportunities",
            {"userId": UID, "funetState": live_down},
            lambda d: (d.get("payload") or {}).get("proposalIsNotDecision") is True
            or bool((d.get("payload") or {}).get("opportunities")),
        ),
        (
            "POST",
            "/v1/jarvis/anticipation/scenarios",
            {
                "userId": UID,
                "text": "Que se passerait-il si je lance ce Live maintenant ?",
                "funetState": live_down,
            },
            lambda d: len((d.get("payload") or {}).get("scenarios") or []) >= 3,
        ),
        (
            "POST",
            "/v1/jarvis/anticipation/predict",
            {
                "userId": UID,
                "text": "Prévoir engagement Live",
                "deep": True,
                "funetState": live_down,
            },
            lambda d: (d.get("payload") or {}).get("executedAction") is False,
        ),
        (
            "POST",
            "/v1/jarvis/anticipation/explain",
            {"userId": UID, "text": "Pourquoi cette anticipation ?"},
            lambda d: (d.get("payload") or {}).get("noFakeExplanation") is True
            or (d.get("payload") or {}).get("explained") is not None,
        ),
        (
            "POST",
            "/v1/jarvis/anticipation/feedback",
            {"userId": UID, "useful": True, "correct": True},
            lambda d: (d.get("payload") or {}).get("noAutomaticBelief") is True,
        ),
        (
            "POST",
            "/v1/jarvis/anticipation/assist",
            {
                "userId": UID,
                "text": "JARVIS, qu'est-ce qui risque de se passer si je lance ce Live maintenant ?",
                "funetState": live_down,
            },
            lambda d: (d.get("payload") or {}).get("userKeepsControl") is True,
        ),
        (
            "POST",
            "/v1/jarvis/knowledge-graph/status",
            {"userId": UID},
            lambda d: (d.get("payload") or {}).get("notSecondKnowledgeGraph") is True,
        ),
        (
            "POST",
            "/v1/jarvis/predictive/status",
            {"userId": UID},
            lambda d: d.get("success") is not False,
        ),
    ]

    ok = 0
    for method, path, body, pred in cases:
        code, data = _req(method, path, body)
        passed = code == 200 and bool(pred(data))
        print(
            f"{'OK' if passed else 'FAIL'} {method} {path} -> {code}"
            + ("" if passed else f" body={json.dumps(data)[:240]}")
        )
        if passed:
            ok += 1

    total = len(cases)
    print(f"RESULT {ok}/{total}")
    return 0 if ok == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
