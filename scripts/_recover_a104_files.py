"""Recover foundation_model runtime.py / artifacts.py from agent transcript Write payloads."""
from __future__ import annotations

import json
from pathlib import Path

TRANSCRIPT = Path(
    r"C:\Users\bro jesus\.cursor\projects\c-Users-bro-jesus-Documents-funet"
    r"\agent-transcripts\a3b00957-4747-4506-9444-433b8109bd02"
    r"\a3b00957-4747-4506-9444-433b8109bd02.jsonl"
)
OUT = Path(__file__).resolve().parents[1] / "scripts" / "_recovered"
WANTED = {"runtime.py": None, "artifacts.py": None}


def main() -> None:
    if not TRANSCRIPT.is_file():
        raise SystemExit(f"missing transcript: {TRANSCRIPT}")
    for line in TRANSCRIPT.open(encoding="utf-8", errors="replace"):
        if "foundation_model" not in line or "Write" not in line:
            continue
        if "runtime.py" not in line and "artifacts.py" not in line:
            continue
        try:
            obj = json.loads(line)
        except Exception:
            continue
        content = ((obj.get("message") or {}).get("content"))
        if not isinstance(content, list):
            continue
        for part in content:
            if not isinstance(part, dict):
                continue
            if part.get("type") != "tool_use" or part.get("name") != "Write":
                continue
            inp = part.get("input") or {}
            path = str(inp.get("path") or "").replace("\\", "/")
            body = inp.get("contents")
            if not body:
                continue
            if path.endswith("foundation_model/runtime.py"):
                WANTED["runtime.py"] = body
                print(f"captured runtime.py len={len(body)}")
            elif path.endswith("foundation_model/artifacts.py"):
                WANTED["artifacts.py"] = body
                print(f"captured artifacts.py len={len(body)}")

    OUT.mkdir(parents=True, exist_ok=True)
    for name, body in WANTED.items():
        if not body:
            print(f"MISSING {name}")
            continue
        target = OUT / name
        target.write_text(body, encoding="utf-8")
        print(f"WROTE {target} bytes={target.stat().st_size}")


if __name__ == "__main__":
    main()
