"""Live probe — Knowledge Synthesis Étape 43."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request

BASE = os.environ.get("JARVIS_BASE", "http://127.0.0.1:8000")
UID = "etape43_live_probe"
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

    rid_holder: dict[str, str] = {}

    def capture_syn(d: dict) -> bool:
        rid = (d.get("payload") or {}).get("researchId")
        if rid:
            rid_holder["id"] = rid
        conf = (d.get("payload") or {}).get("confidence")
        return conf is not None and (d.get("payload") or {}).get("executedAction") is not True

    cases: list[tuple[str, str, dict | None, object]] = [
        (
            "POST",
            "/v1/jarvis/knowledge-synthesis/status",
            {"userId": UID},
            lambda d: (d.get("payload") or {}).get("notSecondKnowledgeEngine") is True,
        ),
        (
            "POST",
            "/v1/jarvis/knowledge-synthesis/request",
            {
                "userId": UID,
                "text": "Renseigne-moi sur cette technologie adaptée à FUNET.",
                "depth": "DEEP",
            },
            lambda d: bool((d.get("payload") or {}).get("researchRequest")),
        ),
        (
            "POST",
            "/v1/jarvis/knowledge-synthesis/search",
            {
                "userId": UID,
                "text": "Qu'est-ce que FUNET?",
                "offline": True,
                "force": True,
            },
            lambda d: (d.get("payload") or {}).get("deduplicated") is True,
        ),
        (
            "POST",
            "/v1/jarvis/knowledge-synthesis/verify",
            {
                "userId": UID,
                "text": "Latence",
                "sources": [
                    {
                        "id": "a",
                        "claim": "Causée par le réseau",
                        "snippet": "Causée par le réseau",
                    },
                    {
                        "id": "b",
                        "claim": "N'est pas causée par le réseau",
                        "snippet": "N'est pas causée par le réseau",
                    },
                ],
            },
            lambda d: (d.get("payload") or {}).get("contradictionsMasked") is False,
        ),
        (
            "POST",
            "/v1/jarvis/knowledge-synthesis/synthesize",
            {
                "userId": UID,
                "text": "Qu'est-ce que JARVIS?",
                "offline": True,
                "force": True,
            },
            capture_syn,
        ),
        (
            "POST",
            "/v1/jarvis/knowledge-synthesis/compare",
            {
                "userId": UID,
                "text": "Option A vs Option B",
                "options": [{"id": "A"}, {"id": "B"}],
                "offline": True,
            },
            lambda d: (d.get("payload") or {}).get("recommendedOption") is None,
        ),
        (
            "POST",
            "/v1/jarvis/knowledge-synthesis/recommend",
            {
                "userId": UID,
                "text": "Cette lib MIT est-elle adaptée à FUNET?",
                "offline": True,
            },
            lambda d: (
                ((d.get("payload") or {}).get("recommendation") or {}).get(
                    "userDecides"
                )
                is True
            ),
        ),
        (
            "POST",
            "/v1/jarvis/knowledge-synthesis/resume",
            {"userId": UID, "researchId": "pending", "action": "resume"},
            lambda d: True,
        ),
        (
            "POST",
            "/v1/jarvis/knowledge-synthesis/assist",
            {
                "userId": UID,
                "text": "Renseigne-moi sur cette technologie et dis-moi si elle est adaptée à FUNET.",
                "offline": True,
            },
            lambda d: (d.get("payload") or {}).get("executedAction") is False,
        ),
        (
            "POST",
            "/v1/jarvis/strategic-planning/status",
            {"userId": UID},
            lambda d: (d.get("payload") or {}).get("notSecondGoalEngine") is True,
        ),
        (
            "POST",
            "/v1/jarvis/research-intel/status",
            {"userId": UID},
            lambda d: (d.get("payload") or {}).get("notSecondSearchEngine") is True,
        ),
    ]

    ok = 0
    for method, path, body, pred in cases:
        b = dict(body or {})
        if b.get("researchId") == "pending":
            b["researchId"] = rid_holder.get("id")
        if path.endswith("/resume"):

            def pred_resume(d: dict) -> bool:
                p = d.get("payload") or {}
                return p.get("found") is not False or p.get("action") == "resume"

            pred = pred_resume
        code, data = _req(method, path, b)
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
