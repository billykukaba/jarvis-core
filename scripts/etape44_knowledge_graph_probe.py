"""Live probe — Knowledge Graph Étape 44."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request

BASE = os.environ.get("JARVIS_BASE", "http://127.0.0.1:8000")
UID = "etape44_live_probe"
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
        with urllib.request.urlopen(req, timeout=30) as resp:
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
            "/v1/jarvis/knowledge-graph/status",
            {"userId": UID},
            lambda d: (d.get("payload") or {}).get("notSecondKnowledgeGraph") is True,
        ),
        (
            "POST",
            "/v1/jarvis/knowledge-graph/upsert-entity",
            {
                "userId": UID,
                "entityId": f"u_{RUN}",
                "name": f"User {RUN}",
                "entityType": "USER",
            },
            lambda d: ((d.get("payload") or {}).get("entity") or {}).get("id")
            == f"u_{RUN}",
        ),
        (
            "POST",
            "/v1/jarvis/knowledge-graph/upsert-entity",
            {
                "userId": UID,
                "entityId": f"live_{RUN}",
                "name": f"Live {RUN}",
                "entityType": "LIVE",
            },
            lambda d: bool((d.get("payload") or {}).get("entity")),
        ),
        (
            "POST",
            "/v1/jarvis/knowledge-graph/relate",
            {
                "userId": UID,
                "fromId": f"u_{RUN}",
                "toId": f"live_{RUN}",
                "relationType": "CREATED",
            },
            lambda d: bool((d.get("payload") or {}).get("relation")),
        ),
        (
            "POST",
            "/v1/jarvis/knowledge-graph/find-path",
            {
                "userId": UID,
                "fromId": f"u_{RUN}",
                "toId": f"live_{RUN}",
            },
            lambda d: (d.get("payload") or {}).get("found") is True,
        ),
        (
            "POST",
            "/v1/jarvis/knowledge-graph/context-graph",
            {
                "userId": UID,
                "funetState": {"live": {"active": True, "id": f"live_{RUN}"}},
            },
            lambda d: bool((d.get("payload") or {}).get("contextGraph")),
        ),
        (
            "POST",
            "/v1/jarvis/knowledge-graph/query",
            {"userId": UID, "text": "Qu'est-ce qui est lié à Fusion ?"},
            lambda d: d.get("success") is not False,
        ),
        (
            "POST",
            "/v1/jarvis/knowledge-graph/resolve",
            {"userId": UID, "text": "FUNET"},
            lambda d: len((d.get("payload") or {}).get("candidates") or []) >= 1,
        ),
        (
            "POST",
            "/v1/jarvis/knowledge-graph/assist",
            {
                "userId": UID,
                "text": "Montre-moi tout ce qui est lié à mon dernier Live.",
                "funetState": {"live": {"active": True, "id": f"live_{RUN}"}},
            },
            lambda d: (d.get("payload") or {}).get("executedAction") is False,
        ),
        (
            "POST",
            "/v1/jarvis/knowledge-synthesis/status",
            {"userId": UID},
            lambda d: (d.get("payload") or {}).get("notSecondKnowledgeEngine") is True,
        ),
        (
            "POST",
            "/v1/jarvis/semantic/status",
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
