"""Live probe — Creative Intelligence Étape 36."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request

BASE = os.environ.get("JARVIS_BASE", "http://127.0.0.1:8000")
UID = "etape36_live_probe"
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
            "/v1/jarvis/creative/status",
            {"userId": UID},
            lambda d: (d.get("payload") or {}).get("notSecondCreatorEngine") is True
            and d.get("autoApplied") is False,
        ),
        (
            "POST",
            "/v1/jarvis/creative/plan",
            {
                "userId": UID,
                "text": f"Fais-moi une publication pour mon Live {RUN}",
                "funetState": {"screen": "live"},
            },
            lambda d: bool((d.get("payload") or {}).get("creativeTask", {}).get("objective")),
        ),
        (
            "POST",
            "/v1/jarvis/creative/brainstorm",
            {"userId": UID, "text": "trois idees de publications", "count": 3},
            lambda d: len((d.get("payload") or {}).get("ideas") or []) >= 3
            and (d.get("payload") or {}).get("userMustChoose") is True,
        ),
        (
            "POST",
            "/v1/jarvis/creative/generate",
            {
                "userId": UID,
                "text": f"Cree une annonce Live FUNET {RUN}",
            },
            lambda d: (d.get("payload") or {}).get("status") == "draft"
            and (d.get("payload") or {}).get("generateIsNotPublish") is True,
        ),
        (
            "POST",
            "/v1/jarvis/creative/variants",
            {
                "userId": UID,
                "text": "Donne-moi trois versions d'une annonce",
                "count": 3,
            },
            lambda d: len((d.get("payload") or {}).get("variants") or []) == 3,
        ),
        (
            "POST",
            "/v1/jarvis/creative/image",
            {
                "userId": UID,
                "text": "Ameliore cette photo style professionnel. Trois styles.",
                "image": {"ref": f"user://photo/{RUN}"},
                "consentMedia": True,
                "count": 3,
            },
            lambda d: (d.get("payload") or {}).get("notSecondImageEngine") is True
            and (d.get("payload") or {}).get("jobId"),
        ),
        (
            "POST",
            "/v1/jarvis/creative/video/storyboard",
            {"userId": UID, "text": f"Video teaser Live {RUN}"},
            lambda d: bool((d.get("payload") or {}).get("storyboard", {}).get("scenes")),
        ),
        (
            "POST",
            "/v1/jarvis/creative/publish-handoff",
            {"userId": UID, "draftId": "missing", "explicitPublish": False},
            lambda d: d.get("success") is False
            and (d.get("payload") or {}).get("requiresExplicitPublish") is True,
        ),
        (
            "POST",
            "/v1/jarvis/creative/assist",
            {"userId": UID, "text": "Cree-moi trois idees de publications."},
            lambda d: (d.get("payload") or {}).get("mode") == "brainstorm",
        ),
        (
            "POST",
            "/v1/jarvis/creator/suggest",
            {"userId": UID, "text": "idee publication Live"},
            lambda d: d.get("success") is not False,
        ),
    ]

    # generate then publish handoff with explicit flag
    code_g, gen = _req(
        "POST",
        "/v1/jarvis/creative/generate",
        {"userId": UID, "text": f"Draft publish chain {RUN}"},
    )
    draft_id = (gen.get("payload") or {}).get("draftId")
    if code_g == 200 and draft_id:
        cases.append(
            (
                "POST",
                "/v1/jarvis/creative/publish-handoff",
                {
                    "userId": UID,
                    "draftId": draft_id,
                    "explicitPublish": True,
                    "text": "publie maintenant",
                },
                lambda d: (d.get("payload") or {})
                .get("actionHandoff", {})
                .get("requiresConfirmation")
                is True,
            )
        )

    failed = 0
    for method, path, body, check in cases:
        code, data = _req(method, path, body)
        ok = code == 200 and bool(check(data))
        print(f"{'OK' if ok else 'FAIL'} {method} {path} -> {code}")
        if not ok:
            failed += 1
            print(f"  body={json.dumps(data, ensure_ascii=True)[:400]}")

    total = len(cases)
    print(f"RESULT {total - failed}/{total}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
