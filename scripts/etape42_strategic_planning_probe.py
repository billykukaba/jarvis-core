"""Live probe — Strategic Planning Étape 42."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request

BASE = os.environ.get("JARVIS_BASE", "http://127.0.0.1:8000")
UID = "etape42_live_probe"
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

    plan_id_holder: dict[str, str] = {}

    def _capture_plan(d: dict) -> bool:
        plan = (d.get("payload") or {}).get("plan") or {}
        pid = plan.get("planId")
        if pid:
            plan_id_holder["id"] = pid
        return bool(pid) and plan.get("executed") is False

    cases: list[tuple[str, str, dict | None, object]] = [
        (
            "POST",
            "/v1/jarvis/strategic-planning/status",
            {"userId": UID},
            lambda d: (d.get("payload") or {}).get("notSecondGoalEngine") is True,
        ),
        (
            "POST",
            "/v1/jarvis/strategic-planning/understand",
            {
                "userId": UID,
                "text": "Je veux faire grandir mon Live.",
            },
            lambda d: (d.get("payload") or {}).get("needsClarification") is True,
        ),
        (
            "POST",
            "/v1/jarvis/strategic-planning/plan",
            {
                "userId": UID,
                "text": "Préparer mon prochain Live et augmenter sa qualité.",
                "force": True,
                "funetState": {"live": {"active": False}},
            },
            _capture_plan,
        ),
        (
            "POST",
            "/v1/jarvis/strategic-planning/compare",
            {
                "userId": UID,
                "text": "Comparer stratégies",
                "options": [
                    {"id": "FAST", "label": "Rapide"},
                    {"id": "SAFE", "label": "Prudente"},
                ],
            },
            lambda d: (d.get("payload") or {}).get("recommendedOption") is None
            and len((d.get("payload") or {}).get("strategyMatrix") or []) >= 2,
        ),
        (
            "POST",
            "/v1/jarvis/strategic-planning/progress",
            {"userId": UID, "planId": "pending"},
            lambda d: True,  # patched below
        ),
        (
            "POST",
            "/v1/jarvis/strategic-planning/adapt",
            {
                "userId": UID,
                "planId": "pending",
                "reason": "world_changed",
                "funetState": {"live": {"active": True}},
            },
            lambda d: True,
        ),
        (
            "POST",
            "/v1/jarvis/strategic-planning/resume",
            {"userId": UID, "planId": "pending", "action": "suspend"},
            lambda d: (d.get("payload") or {}).get("action") == "suspend",
        ),
        (
            "POST",
            "/v1/jarvis/strategic-planning/assist",
            {
                "userId": UID,
                "text": "Aide-moi à préparer mon prochain Live.",
                "force": True,
            },
            lambda d: "GOAL" in ((d.get("payload") or {}).get("pipeline") or [])
            and (d.get("payload") or {}).get("executed") is False,
        ),
        (
            "POST",
            "/v1/jarvis/causal-reasoning/status",
            {"userId": UID},
            lambda d: (d.get("payload") or {}).get("notSecondDecisionEngine") is True,
        ),
        (
            "POST",
            "/v1/jarvis/goals/assist",
            {"userId": UID, "question": f"objectif probe {RUN}"},
            lambda d: d.get("success") is not False,
        ),
    ]

    ok = 0
    for method, path, body, pred in cases:
        b = dict(body or {})
        if "planId" in b and b["planId"] == "pending":
            b["planId"] = plan_id_holder.get("id")
        if path.endswith("/progress"):

            def pred_progress(d: dict, _pid=plan_id_holder) -> bool:
                return "breakdown" in (d.get("payload") or {}) or (
                    d.get("payload") or {}
                ).get("denied") is not True

            pred = pred_progress
        if path.endswith("/adapt"):

            def pred_adapt(d: dict) -> bool:
                plan = (d.get("payload") or {}).get("plan") or {}
                return int(plan.get("version") or 0) >= 2 or d.get("success") is False

            pred = pred_adapt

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
