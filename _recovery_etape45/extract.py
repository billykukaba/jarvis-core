"""Extract Étape 45 anticipation sources from agent transcript."""
from __future__ import annotations

import json
from pathlib import Path

TRANSCRIPT = Path(
    r"C:\Users\dev_prl_pro\.cursor\projects\c-Users-dev-prl-pro-funet"
    r"\agent-transcripts\bfa77324-dc06-4ce1-8a31-93918e481811"
    r"\bfa77324-dc06-4ce1-8a31-93918e481811.jsonl"
)
OUT = Path(__file__).resolve().parent

# Map recovered basename -> path suffix to match
WANTED = {
    "anticipation_core.py": "anticipation_intelligence/anticipation_core.py",
    "engine.py": "anticipation_intelligence/engine.py",
    "public_router.py": "anticipation_intelligence/public_router.py",
    "__init__.py": "anticipation_intelligence/__init__.py",
    "test_anticipation_etape45.py": "tests/test_anticipation_etape45.py",
    "etape45_anticipation_probe.py": "scripts/etape45_anticipation_probe.py",
}

found: dict[str, str] = {}
wiring: list[dict] = []

for i, line in enumerate(TRANSCRIPT.open(encoding="utf-8"), 1):
    try:
        obj = json.loads(line)
    except Exception:
        continue
    content = (obj.get("message") or {}).get("content") or []
    if not isinstance(content, list):
        continue
    for part in content:
        if not isinstance(part, dict) or part.get("type") != "tool_use":
            continue
        name = part.get("name")
        inp = part.get("input") or {}
        path = (inp.get("path") or "").replace("\\", "/")
        if name == "Write":
            for key, suffix in WANTED.items():
                if path.endswith(suffix) or path.endswith(key):
                    # Prefer exact package paths for engine/__init__/public_router
                    if key in ("engine.py", "__init__.py", "public_router.py"):
                        if "anticipation_intelligence" not in path:
                            continue
                    found[key] = inp.get("contents") or ""
        if name == "StrReplace":
            blob = (inp.get("new_string") or "") + (inp.get("old_string") or "")
            if any(x in path for x in ("main.py", "engine_registry.py", "schemas.py")):
                if "anticipation" in blob.lower() or "Anticipation" in blob:
                    wiring.append(
                        {
                            "line": i,
                            "path": inp.get("path"),
                            "old_string": inp.get("old_string"),
                            "new_string": inp.get("new_string"),
                        }
                    )

for key, text in found.items():
    (OUT / key).write_text(text, encoding="utf-8")
    print(f"OK {key}: chars={len(text)} lines={text.count(chr(10)) + 1}")

(OUT / "_wiring.json").write_text(
    json.dumps(wiring, indent=2, ensure_ascii=False), encoding="utf-8"
)
print(f"wiring snippets: {len(wiring)}")
missing = [k for k in WANTED if k not in found]
print("missing:", missing)
