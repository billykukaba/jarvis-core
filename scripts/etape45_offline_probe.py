"""Quick offline probe of Étape 4–5 command expectations."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.jarvis_command.command_engine import process_funet_command

CASES = [
    ("Ouvre Home", "OPEN_HOME"),
    ("Ouvre Chat", "OPEN_CHAT"),
    ("Ouvre Flow", "OPEN_FLOW"),
    ("Publie un message", "CLARIFY"),
    ("Cherche un utilisateur", "CLARIFY"),
    ("Va sur l'accueil", "OPEN_HOME"),
    ("Montre-moi mes messages", "OPEN_CHAT"),
    ("Je veux publier quelque chose", "CLARIFY"),
    ("Trouve cet utilisateur", "SEARCH_USER"),
    ("publie Bonjour FUNET", "CREATE_POST"),
    ("xyzabc nonsense", "UNKNOWN"),
    ("ouvre", "CLARIFY"),
]

if __name__ == "__main__":
    ok = 0
    for text, expect in CASES:
        res = process_funet_command(user_id="u", text=text)
        action = res["action"]
        passed = action == expect and bool(res.get("message"))
        ok += int(passed)
        mark = "OK" if passed else "FAIL"
        print(f"{mark} {text!r} => {action} (expect {expect}) | {res['message'][:70]}")
    print(f"PASS {ok}/{len(CASES)}")
    raise SystemExit(0 if ok == len(CASES) else 1)
