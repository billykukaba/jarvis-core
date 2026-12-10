"""Official OLMo 3 7B Instruct inventory. No downloads happen here."""

from __future__ import annotations

from typing import Any

TARGET_MODEL_ID = "allenai/Olmo-3-7B-Instruct"
TARGET_LICENSE = "Apache-2.0"
HF_MODEL_URL = "https://huggingface.co/allenai/Olmo-3-7B-Instruct"
PROJECT_PAGE = "https://allenai.org/olmo"

# Verified from Hugging Face tree API (sizes in bytes) at revision
# 6e5971d9eba42665f5bd5a0fcf047f299ce1dccc.
WEIGHT_SHARDS = (
    ("model-00001-of-00003.safetensors", 4_969_984_976),
    ("model-00002-of-00003.safetensors", 4_981_161_496),
    ("model-00003-of-00003.safetensors", 4_644_917_240),
)

# Official LFS content SHA-256 from Hugging Face X-Linked-ETag (curl -sI -L
# on resolve/<revision>/<filename>). Used for post-download integrity checks.
WEIGHT_SHARD_SHA256 = {
    "model-00001-of-00003.safetensors": (
        "e7bd4c8ba52177a815aee5929cb458a116a65799688d3e51402500a1cb77023c"
    ),
    "model-00002-of-00003.safetensors": (
        "ea92aa0499a2ca02400e5d87324009e172bdbfb9809f2ac501485d8224382328"
    ),
    "model-00003-of-00003.safetensors": (
        "d50f95e4f2ec5fc4fbce6217cbf54fd1d700928b05e5550c8ee08bf4ba948925"
    ),
}

OFFICIAL_REVISION = "6e5971d9eba42665f5bd5a0fcf047f299ce1dccc"

TOKENIZER_FILES = (
    "tokenizer.json",
    "tokenizer_config.json",
    "special_tokens_map.json",
    "vocab.json",
    "merges.txt",
    "chat_template.jinja",
)


def weight_bytes_total() -> int:
    return sum(size for _, size in WEIGHT_SHARDS)


def official_inventory() -> dict[str, Any]:
    return {
        "target_model_id": TARGET_MODEL_ID,
        "revision": OFFICIAL_REVISION,
        "license_weights": TARGET_LICENSE,
        "license_verification": "verified_hf_card_apache-2.0",
        "project_page": PROJECT_PAGE,
        "model_card": HF_MODEL_URL,
        "architecture": "Olmo3ForCausalLM",
        "parameters_bf16": 7_298_011_136,
        "weight_shards": [
            {
                "name": name,
                "bytes": size,
                "sha256": WEIGHT_SHARD_SHA256.get(name),
            }
            for name, size in WEIGHT_SHARDS
        ],
        "weight_bytes_total": weight_bytes_total(),
        "weight_gib_approx": round(weight_bytes_total() / (1024**3), 2),
        "http_range_supported": True,
        "tokenizer_files": list(TOKENIZER_FILES),
        "stages_related": {
            "base": "allenai/Olmo-3-7B",
            "sft": "allenai/Olmo-3-7B-Instruct-SFT",
            "dpo": "allenai/Olmo-3-7B-Instruct-DPO",
            "final_rlvr": TARGET_MODEL_ID,
        },
        "training_data": {
            "pretrain": "Dolma 3 (documented by Ai2; not bundled in OMNI)",
            "post_train": "Dolci / Dolci-Instruct-RL-7B (HF dataset tag; not downloaded)",
            "integrated_into_omni": False,
            "download_status": "not_downloaded",
        },
        "code_repos": {
            "olmo_core": "https://github.com/allenai/OLMo-core",
            "open_instruct": "https://github.com/allenai/open-instruct",
            "olmo_eval": "https://github.com/allenai/OLMo-Eval",
            "integrated_into_omni": False,
        },
        "weights_downloaded": False,
        "tokenizer_downloaded": False,
        "checkpoints_downloaded": False,
        "azure_used": False,
    }
