"""Recover corrupted foundation_model artifacts.py / runtime.py from Cursor history or transcript."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FM = ROOT / "app" / "foundation_model"
HIST = Path.home() / "AppData/Roaming/Cursor/User/History"
TRANSCRIPT = Path.home() / (
    ".cursor/projects/c-Users-bro-jesus-Documents-funet/agent-transcripts/"
    "a3b00957-4747-4506-9444-433b8109bd02/a3b00957-4747-4506-9444-433b8109bd02.jsonl"
)


def syntax_ok(text: str) -> bool:
    try:
        compile(text, "<recover>", "exec")
        return True
    except SyntaxError:
        return False


def recover_from_history(suffix: str) -> str | None:
    if not HIST.exists():
        return None
    best: tuple[float, str] | None = None
    for entries in HIST.glob("*/entries.json"):
        try:
            data = json.loads(entries.read_text(encoding="utf-8"))
        except Exception:
            continue
        resource = str(data.get("resource") or "").replace("\\", "/")
        if f"foundation_model/{suffix}" not in resource and not resource.endswith(suffix):
            continue
        if "foundation_model" not in resource:
            continue
        for version in entries.parent.iterdir():
            if version.name == "entries.json" or version.is_dir():
                continue
            try:
                txt = version.read_text(encoding="utf-8", errors="replace")
            except Exception:
                continue
            if not syntax_ok(txt):
                continue
            if "def " not in txt:
                continue
            mtime = version.stat().st_mtime
            if best is None or mtime > best[0]:
                best = (mtime, txt)
    return None if best is None else best[1]


def recover_from_transcript(path_end: str) -> str | None:
    if not TRANSCRIPT.is_file():
        return None
    needle = path_end.replace("\\", "/")
    last = None
    with TRANSCRIPT.open(encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if '"Write"' not in line or needle not in line:
                continue
            try:
                obj = json.loads(line)
            except Exception:
                continue
            for part in obj.get("message", {}).get("content", []) or []:
                if not isinstance(part, dict) or part.get("type") != "tool_use":
                    continue
                if part.get("name") != "Write":
                    continue
                inp = part.get("input") or {}
                p = str(inp.get("path") or "").replace("\\", "/")
                if not p.endswith(needle):
                    continue
                contents = inp.get("contents")
                if isinstance(contents, str) and syntax_ok(contents):
                    last = contents
    return last


def main() -> None:
    for name in ("artifacts.py", "runtime.py"):
        text = recover_from_history(name) or recover_from_transcript(f"foundation_model/{name}")
        if not text:
            print(f"FAIL {name}: no recoverable version")
            continue
        target = FM / name
        backup = FM / f"{name}.corrupt.bak"
        if target.is_file():
            backup.write_text(target.read_text(encoding="utf-8", errors="replace"), encoding="utf-8")
        target.write_text(text, encoding="utf-8")
        print(f"RECOVERED {name} bytes={len(text)} lines={text.count(chr(10))+1} syntax_ok={syntax_ok(text)}")


if __name__ == "__main__":
    main()
