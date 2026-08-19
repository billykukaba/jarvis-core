"""Live probe — Relational Understanding Étape 49."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

BASE = os.environ.get("JARVIS_BASE", "http://127.0.0.1:8025")
UID = "etape49_live_probe"


def _req(method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        f"{BASE}{path}",
        data=data,
        method=method,
        headers={"Content-Type": "application/json"} if body is not None else {},
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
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
            "/v1/jarvis/relational/status",
            {"userId": UID},
            lambda d: (d.get("payload") or {}).get("notSecondKnowledgeGraph") is True
            and (d.get("payload") or {}).get("etape") == 49,
        ),
        (
            "POST",
            "/v1/jarvis/relational/understand",
            {
                "userId": UID,
                "text": "Publie cette photo.",
            },
            lambda d: any(
                e.get("type") == "PHOTO"
                for e in ((d.get("payload") or {}).get("entities") or [])
            ),
        ),
        (
            "POST",
            "/v1/jarvis/relational/understand",
            {
                "userId": UID,
                "text": "Ajoute-la au live.",
            },
            lambda d: ((d.get("payload") or {}).get("referenceResolution") or {}).get(
                "resolved"
            )
            is True,
        ),
        (
            "POST",
            "/v1/jarvis/relational/disambiguate",
            {
                "userId": UID,
                "text": "Marie",
                "candidates": [
                    {"id": "1", "name": "Marie"},
                    {"id": "2", "name": "Marie"},
                ],
            },
            lambda d: (d.get("payload") or {}).get("needsClarification") is True,
        ),
        (
            "POST",
            "/v1/jarvis/relational/relate",
            {
                "userId": UID,
                "fromId": "uA",
                "toId": "uB",
                "relationType": "FOLLOWS",
            },
            lambda d: d.get("success") is True,
        ),
        (
            "POST",
            "/v1/jarvis/relational/relate",
            {
                "userId": UID,
                "fromId": "uA",
                "toId": "uB",
                "relationType": "BLOCKS",
            },
            lambda d: True,  # conflicts checked below via /conflicts
        ),
        (
            "POST",
            "/v1/jarvis/relational/conflicts",
            {"userId": UID},
            lambda d: len((d.get("payload") or {}).get("conflicts") or []) >= 1
            or (d.get("payload") or {}).get("arbitraryDeleteForbidden") is True,
        ),
        (
            "POST",
            "/v1/jarvis/relational/assist",
            {
                "userId": UID,
                "text": "JARVIS, qui a participé à cette Fusion ?",
            },
            lambda d: (d.get("payload") or {}).get("voiceAccess") is True
            or d.get("success") is True,
        ),
        (
            "POST",
            "/v1/jarvis/universal-research/status",
            {"userId": UID},
            lambda d: (d.get("payload") or {}).get("etape") == 48,
        ),
        (
            "POST",
            "/v1/jarvis/knowledge-graph/status",
            {"userId": UID},
            lambda d: d.get("success") is not False,
        ),
    ]

    failed = 0
    for method, path, body, pred in cases:
        code, data = _req(method, path, body)
        ok = code == 200 and bool(pred(data))
        print(f"{'OK' if ok else 'FAIL'} {method} {path} -> {code}")
        if not ok:
            failed += 1
            print(json.dumps(data, ensure_ascii=False)[:500])

    print(f"RESULT {len(cases) - failed}/{len(cases)}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
