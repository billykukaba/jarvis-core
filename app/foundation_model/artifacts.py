"""A10.3 — download / verify local OLMo artifacts. No silent full-weight auto-load."""

from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path
from typing import Any

from app.foundation_model.inventory import (
    HF_MODEL_URL,
    OFFICIAL_REVISION,
    TARGET_LICENSE,
    TARGET_MODEL_ID,
    TOKENIZER_FILES,
    WEIGHT_SHARD_SHA256,
    WEIGHT_SHARDS,
    weight_bytes_total,
)
from app.foundation_model.runtime import default_model_root, ensure_model_root, path_inventory

# Config / meta files needed alongside tokenizer & weights
CONFIG_FILES = (
    "config.json",
    "generation_config.json",
    "model.safetensors.index.json",
    "README.md",
)

TOKENIZER_REQUIRED = (
    "tokenizer.json",
    "tokenizer_config.json",
    "special_tokens_map.json",
    "vocab.json",
    "merges.txt",
)


def official_ref() -> dict[str, Any]:
    return {
        "model_id": TARGET_MODEL_ID,
        "revision": OFFICIAL_REVISION,
        "url": HF_MODEL_URL,
        "license_card": TARGET_LICENSE,
        "architecture": "Olmo3ForCausalLM",
        "weight_bytes_expected": weight_bytes_total(),
        "weight_shards_expected": [
            {
                "name": n,
                "bytes": b,
                "sha256": WEIGHT_SHARD_SHA256.get(n),
            }
            for n, b in WEIGHT_SHARDS
        ],
        "http_range_supported": True,
        "sources": {
            "hf_model": HF_MODEL_URL,
            "hf_api": f"https://huggingface.co/api/models/{TARGET_MODEL_ID}",
            "hf_tree": f"https://huggingface.co/api/models/{TARGET_MODEL_ID}/tree/{OFFICIAL_REVISION}",
            "project": "https://allenai.org/olmo",
            "sha256_source": "Hugging Face X-Linked-ETag on resolve/<revision>/<file> (curl -sI -L)",
        },
    }


def artifact_root() -> Path:
    return ensure_model_root()


def _file_ok(path: Path, expected_size: int | None = None) -> dict[str, Any]:
    if not path.is_file():
        return {"path": str(path), "present": False, "size": 0, "size_ok": False}
    size = path.stat().st_size
    size_ok = True if expected_size is None else size == expected_size
    return {
        "path": str(path),
        "present": True,
        "size": size,
        "expected_size": expected_size,
        "size_ok": size_ok,
        "incomplete": expected_size is not None and size != expected_size,
    }


def verify_local_artifacts(root: Path | None = None) -> dict[str, Any]:
    root = root or artifact_root()
    tok = {name: _file_ok(root / name) for name in TOKENIZER_REQUIRED}
    # optional chat template
    tok["chat_template.jinja"] = _file_ok(root / "chat_template.jinja")
    cfg = {name: _file_ok(root / name) for name in CONFIG_FILES if name != "README.md"}
    weights = {
        name: _file_ok(root / name, expected)
        for name, expected in WEIGHT_SHARDS
    }
    # Partial downloads must never count as complete shards.
    partials: dict[str, Any] = {}
    for name, expected in WEIGHT_SHARDS:
        part = root / f"{name}.omni.part"
        if part.is_file():
            partials[name] = {
                "path": str(part),
                "size": part.stat().st_size,
                "expected_size": expected,
                "complete": False,
                "note": "partial_not_final",
            }
    tok_complete = all(tok[n]["present"] and tok[n]["size"] > 0 for n in TOKENIZER_REQUIRED)
    weights_complete = all(item["size_ok"] for item in weights.values())
    return {
        "root": str(root),
        "revision_target": OFFICIAL_REVISION,
        "tokenizer": tok,
        "tokenizer_complete": tok_complete,
        "config": cfg,
        "config_present": bool(cfg.get("config.json", {}).get("present")),
        "weights": weights,
        "weight_partials": partials,
        "weights_complete": weights_complete,
        "weight_bytes_on_disk": sum(item["size"] for item in weights.values() if item["present"]),
        "weight_bytes_expected": weight_bytes_total(),
        "official_sha256": dict(WEIGHT_SHARD_SHA256),
        "inventory": path_inventory(root if root.is_dir() else None),
    }


def download_files(
    filenames: list[str],
    *,
    allow: bool,
    revision: str = OFFICIAL_REVISION,
) -> dict[str, Any]:
    """Download specific files via huggingface_hub (resumable)."""
    if not allow:
        return {
            "status": "BLOCKED",
            "reason": "download_not_authorized",
            "downloaded": [],
            "errors": [],
        }
    root = artifact_root()
    try:
        from huggingface_hub import hf_hub_download
    except Exception as exc:
        return {"status": "FAILED", "reason": f"huggingface_hub_missing:{exc}", "downloaded": [], "errors": [str(exc)]}

    downloaded: list[dict[str, Any]] = []
    errors: list[str] = []
    started = time.time()
    for name in filenames:
        dest = root / name
        try:
            path = hf_hub_download(
                repo_id=TARGET_MODEL_ID,
                filename=name,
                revision=revision,
                local_dir=str(root),
                local_dir_use_symlinks=False,
            )
            size = Path(path).stat().st_size if Path(path).is_file() else 0
            downloaded.append({"name": name, "path": str(path), "size": size})
        except Exception as exc:
            errors.append(f"{name}:{exc}")
    return {
        "status": "OK" if not errors else ("PARTIAL" if downloaded else "FAILED"),
        "revision": revision,
        "root": str(root),
        "downloaded": downloaded,
        "errors": errors,
        "elapsed_sec": round(time.time() - started, 2),
        "simulated": False,
    }


def download_tokenizer(*, allow: bool = False, revision: str = OFFICIAL_REVISION) -> dict[str, Any]:
    files = list(TOKENIZER_REQUIRED) + ["chat_template.jinja", "config.json", "generation_config.json"]
    result = download_files(files, allow=allow, revision=revision)
    result["phase"] = "tokenizer"
    result["verify"] = verify_local_artifacts()
    _write_meta("tokenizer_download", result)
    return result


def download_weights(*, allow: bool = False, revision: str = OFFICIAL_REVISION) -> dict[str, Any]:
    # Resume: skip shards already matching expected size
    root = artifact_root()
    needed: list[str] = []
    skipped: list[str] = []
    for name, expected in WEIGHT_SHARDS:
        info = _file_ok(root / name, expected)
        if info["size_ok"]:
            skipped.append(name)
        else:
            needed.append(name)
    if "model.safetensors.index.json" not in [p.name for p in root.glob("model.safetensors.index.json")]:
        needed.append("model.safetensors.index.json")
    # Always ensure index present
    if not (root / "model.safetensors.index.json").is_file():
        if "model.safetensors.index.json" not in needed:
            needed.append("model.safetensors.index.json")

    free = _disk_free_bytes(root)
    need_bytes = sum(b for n, b in WEIGHT_SHARDS if n in needed)
    if allow and free and need_bytes and free < need_bytes + 2 * 1024**3:
        return {
            "status": "BLOCKED",
            "reason": "insufficient_disk_space",
            "free_bytes": free,
            "need_bytes": need_bytes,
            "skipped_complete": skipped,
            "simulated": False,
        }

    result = download_files(needed, allow=allow, revision=revision)
    result["phase"] = "weights"
    result["skipped_complete"] = skipped
    result["verify"] = verify_local_artifacts()
    _write_meta("weights_download", result)
    return result


def test_tokenizer_roundtrip(root: Path | None = None) -> dict[str, Any]:
    """REAL tokenizer load + encode/decode (local_files_only)."""
    root = root or artifact_root()
    verify = verify_local_artifacts(root)
    if not verify["tokenizer_complete"]:
        return {
            "status": "NOT_READY",
            "reason": "tokenizer_incomplete",
            "verify": verify,
            "simulated": False,
            "real_load": False,
        }
    try:
        from transformers import AutoTokenizer
    except Exception as exc:
        return {"status": "FAILED", "reason": f"transformers_import:{exc}", "simulated": False, "real_load": False}

    samples = [
        "Bonjour OMNI, ça va ?",
        "Hello OLMo — encode/decode check.",
        "Spéciaux: éàùç € ¥ 日本語 🚀 <tag>",
        "Code: def f(x): return x**2",
    ]
    try:
        tok = AutoTokenizer.from_pretrained(str(root), local_files_only=True)
        results = []
        for text in samples:
            ids = tok.encode(text, add_special_tokens=False)
            decoded = tok.decode(ids, skip_special_tokens=True)
            results.append(
                {
                    "input": text,
                    "n_tokens": len(ids),
                    "decoded": decoded,
                    "roundtrip_ok": decoded.replace(" ", "") == text.replace(" ", "")
                    or text in decoded
                    or decoded in text,
                }
            )
        chat_ok = False
        try:
            rendered = tok.apply_chat_template(
                [{"role": "user", "content": "Dis bonjour en une phrase."}],
                tokenize=False,
                add_generation_prompt=True,
            )
            chat_ok = isinstance(rendered, str) and len(rendered) > 0
        except Exception as exc:
            rendered = f"chat_template_error:{exc}"
        return {
            "status": "OK",
            "real_load": True,
            "simulated": False,
            "samples": results,
            "chat_template_ok": chat_ok,
            "chat_preview": str(rendered)[:200],
            "tokenizer_class": type(tok).__name__,
        }
    except Exception as exc:
        return {"status": "FAILED", "reason": str(exc), "real_load": False, "simulated": False}


def attempt_model_load_report() -> dict[str, Any]:
    """Delegate to TransformersBackend.try_load_model — never invents success."""
    from app.foundation_model.backends.transformers_backend import TransformersBackend
    from app.foundation_model.hardware import load_decision

    decision = load_decision()
    backend = TransformersBackend()
    started = time.time()
    result = backend.try_load_model()
    result["elapsed_sec"] = round(time.time() - started, 2)
    result["hardware_gate"] = {
        "allowed": decision["allowed"],
        "reasons": decision["reasons"],
    }
    result["verify"] = verify_local_artifacts()
    _write_meta("load_attempt", result)
    return result


def sha256_file(path: Path, *, max_bytes: int | None = None) -> str | None:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    total = 0
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
            total += len(chunk)
            if max_bytes is not None and total >= max_bytes:
                break
    return h.hexdigest()


def verify_weight_sha256(root: Path | None = None, *, only_complete: bool = True) -> dict[str, Any]:
    """Compare complete local shards to official X-Linked-ETag SHA-256 values."""
    root = root or artifact_root()
    results: dict[str, Any] = {}
    all_ok = True
    for name, expected in WEIGHT_SHARDS:
        path = root / name
        info = _file_ok(path, expected)
        entry: dict[str, Any] = {
            "present": info["present"],
            "size_ok": info["size_ok"],
            "size": info["size"],
            "expected_sha256": WEIGHT_SHARD_SHA256.get(name),
        }
        if only_complete and not info["size_ok"]:
            entry["status"] = "SKIPPED_INCOMPLETE"
            entry["sha256_ok"] = False
            all_ok = False
            results[name] = entry
            continue
        if not info["present"]:
            entry["status"] = "MISSING"
            entry["sha256_ok"] = False
            all_ok = False
            results[name] = entry
            continue
        got = sha256_file(path)
        entry["sha256"] = got
        entry["sha256_ok"] = bool(got and got == WEIGHT_SHARD_SHA256.get(name))
        entry["status"] = "OK" if entry["sha256_ok"] else "MISMATCH"
        if not entry["sha256_ok"]:
            all_ok = False
        results[name] = entry
    return {
        "all_sha256_ok": all_ok,
        "shards": results,
        "source": "Hugging Face X-Linked-ETag",
        "revision": OFFICIAL_REVISION,
    }


def _disk_free_bytes(path: Path) -> int:
    import shutil

    try:
        return int(shutil.disk_usage(str(path)).free)
    except Exception:
        return 0


def _write_meta(name: str, payload: dict[str, Any]) -> None:
    root = artifact_root()
    meta = root / "omni_meta"
    meta.mkdir(parents=True, exist_ok=True)
    target = meta / f"{name}.json"
    target.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")


def sync_env_local_path() -> str:
    """Ensure OMNI_OLMO_LOCAL_PATH points at the prepared root for this process."""
    root = str(artifact_root())
    os.environ["OMNI_OLMO_LOCAL_PATH"] = root
    return root
