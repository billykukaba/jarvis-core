# A10.4 — Audit des options de chargement OLMo 3 7B Instruct

**Host :** ~7,91 GiB RAM · GPU GT 740M 2 GiB · `torch 2.7.1+cpu` (CUDA=false)  
**Artefacts A10.3 :** 3 shards safetensors + tokenizer + index (SHA-256 OK)  
**Architecture :** `Olmo3ForCausalLM` (Transformers ≥4.57)

## Options examinées

| Id | Méthode | Compat OLMo 3 | Windows | Licence | Verdict host |
| --- | --- | --- | --- | --- | --- |
| `bf16_full_cpu` | Transformers FP16/BF16 CPU | Oui | Oui | Apache/BSD | **BLOQUÉ** (~14,6 GiB + headroom) |
| `cpu_disk_offload` | Transformers + Accelerate offload | Oui (safetensors A10.3) | Oui | accelerate Apache-2.0 | **RETENU** (expérimental, lent) |
| `bnb_8bit` / `bnb_4bit` | bitsandbytes | Théorique HF | Difficile | MIT | **BLOQUÉ** — CUDA requis |
| `gguf_q4_llamacpp` | llama.cpp GGUF | À prouver | Oui | MIT + dérivé Apache-2.0 | Backend prêt ; **pas de GGUF local** |

## Résultats réels

| Essai | Résultat |
| --- | --- |
| BF16 full | BLOCKED (gate matériel non contourné) |
| `cpu_disk_offload` load | READY · `Olmo3ForCausalLM` · 7 298 011 136 params · ~390–580 s |
| Sampling long | Crash natif `0xC0000005` |
| Backend greedy FR/EN | `OK` / `Hello` |
| OlmoAdapter FR/EN/explain | `France` / `Blue` / `FUNET est un outil automatisé pour proposer` |
| Flag requis | `OMNI_OLMO_ALLOW_EXPERIMENTAL_LOAD=1` |

## Modules

- `load_strategy.py` — audit / sélection
- `backends/transformers_backend.py` — load / generate (greedy si offload)
- `backends/llama_cpp_backend.py` — GGUF optionnel
- `scripts/a104_*.py` — tentatives journalisées

`cycle_integration_validated` reste **false** jusqu’à A10.5+.
