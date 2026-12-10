# OLMo × OMNI — Intégration (A10)

## Variante retenue

| Champ | Valeur | Confiance |
| --- | --- | --- |
| Modèle | `allenai/Olmo-3-7B-Instruct` | Vérifié (HF API) |
| Licence poids | Apache-2.0 | Vérifié (card + tag `license:apache-2.0`) |
| Architecture | `Olmo3ForCausalLM` / `olmo3` | Vérifié |
| Paramètres BF16 | 7 298 011 136 | Vérifié (`safetensors.total`) |
| Poids shards | 4 969 984 976 + 4 981 161 496 + 4 644 917 240 = **14 596 063 712 octets** (~13,59 GiB) | Vérifié (tree API) |
| Stages liés | Base / Instruct-SFT / Instruct-DPO / Instruct (RLVR) | Vérifié (model card) |
| Données | Dolma 3 + Dolci (documentées ; **non téléchargées**) | Partiellement vérifié |
| Code Ai2 | OLMo-core, open-instruct, OLMo-Eval | Vérifié (liens officiels) ; **non vendored** |

Sources : https://allenai.org/olmo · https://huggingface.co/allenai/Olmo-3-7B-Instruct · https://github.com/allenai

## Architecture de collaboration (sans second cerveau)

```
Utilisateur / FUNET
        │
        ▼
 CognitiveSuperCore.run_sync  ◄── cycle unique, mémoire unique, orchestrateur unique
        │
        ├── PermissionBoundary / A9 authorize
        ├── MissionEngine / agents (20) / profils (110)
        ├── moteurs (35) via registre
        └── signal foundation_model  (ou route omni_foundation_olmo)
                │
                ▼
     collaboration.collaborate / collaborate_in_cycle
                │
                ├── OlmoAdapter.generate (optionnel, OMNI_OLMO_CALL_IN_CYCLE=1)
                ├── tool_requests → parse_many → authorize (A9)
                ├── exécution OMNI : run_engine / AgentOrchestrator
                ├── résultats = untrusted_data (jamais instructions)
                └── signal enrichi → suite du même run_sync
```

Règles :

- OLMo ne remplace pas OMNI ; **pas de second orchestrateur**.
- Proposition ≠ autorisation ≠ exécution ; OLMo n’exécute jamais.
- Mémoire privée jamais envoyée au modèle (`private_memory_not_sent_to_foundation_model`).
- `olmo_connected` vrai seulement si gen réelle OK + `models_called`.
- `cycle_integration_validated` vrai après boucle collab (parse/auth/exécute ou refus A9) dans le cycle.
- Azure hors périmètre A10.

## Runtime retenu (A10.2)

| Runtime | Licence code | Compatibilité OLMo 3 | État A10.2 |
| --- | --- | --- | --- |
| **Hugging Face Transformers ≥4.57 + PyTorch** | Apache-2.0 + BSD-3-Clause | Officiel (`Olmo3ForCausalLM`, docs HF) | **Choisi et installé** (torch CPU 2.7.1) |
| vLLM | Apache-2.0 | Documenté sur carte modèle | Écarté (GPU Kepler 2 Go) |
| llama.cpp / GGUF | MIT | **Non démontré** pour arch `olmo3` ici | Non retenu |
| SGLang | Apache-2.0 | Non vérifié ici | Reporté |

**Justification :** seul runtime avec support officiel vérifié d’OLMo 3 sous Windows, licences compatibles, backend interchangeable derrière `OlmoAdapter`.

**Séparation des stades :** runtime installé ≠ tokenizer local ≠ poids téléchargés ≠ modèle chargé ≠ inférence réelle ≠ `olmo_connected`.

Modules : `app/foundation_model/runtime.py`, `backends/transformers_backend.py` (`ensure_tokenizer`, `try_load_model`, `unload`).

## A10.1 — Contrats livrés

| Élément | Module |
| --- | --- |
| Catalogue outils | `app/foundation_model/tool_catalog.py` |
| Parsing / staging auth | `app/foundation_model/tool_parse.py` |
| Contexte contrôlé | `app/foundation_model/controlled_context.py` |
| Tests | `tests/test_foundation_a10_1_tools.py` |

Règle : proposition parsée ≠ autorisée ≠ exécutée. `executed` et `olmo_connected` restent faux.

## Sous-étapes restantes

| Id | Contenu | Bloqué par |
| --- | --- | --- |
| A10.2 | Runtime Transformers/PyTorch | **Fait** |
| A10.3 | Poids + tokenizer locaux | **Artefacts OK** (3 shards SHA-256) |
| A10.4 | Inférence réelle dans l’adaptateur | **Fait** via `cpu_disk_offload` (lent) ; BF16 gate intact ; `olmo_connected` après gen OK |
| A10.5 | Boucle outils agents ↔ OLMo (exécution OMNI) | **Fait** |
| A10.6 | Raisonnement / intent / plan / discovery agents / tool extract | **Fait** — validation humaine requise |
| A10.7 | Validation finale A10 | **Ne pas démarrer** sans validation A10.6 |

## A10.5 — Collaboration

| Élément | Détail |
| --- | --- |
| Boucle | `app/foundation_model/collaboration.py` |
| Inventaire | `ecosystem_inventory.py` (35 moteurs / 20 agents / 110 profils) |
| Pont cycle | `cycle_bridge.assist_with_foundation` → `assist_collaborative` |
| Route cycle | `omni_foundation_olmo` → `collaborate_in_cycle` |
| Tests simulés | `tests/test_foundation_a10_5_collaboration.py` (propositions injectées, exécution réelle) |
| Tests OLMo réel | gated `OMNI_OLMO_CALL_IN_CYCLE=1` (RAM / offload) |
| Stubs absents | `multimodal`, `voice`, `vision`, `avatar`, `creative`, `search`, `social` |
| Fondation non chargée (handler OK) | `model_router`, `llm_gateway` → `NOT_CONNECTED` tant que load/gen non actifs |
| Gated (handler OK) | `tool_execution`, `continuous_task` → `BLOCKED` sans auth |
| Limites | `max_rounds≤4`, `max_tools_per_round≤8`, timeout outils configurable |
| Preuves | `%LOCALAPPDATA%\omni-olmo\Olmo-3-7B-Instruct\omni_meta\a105_*.json` |

## A10.6 — Raisonnement et orchestration

| Élément | Détail |
| --- | --- |
| Intent / plan | `app/foundation_model/reasoning.py` (déterministe ; enrichit le contexte OLMo) |
| Discovery agents | `agent_discovery.py` — orchestrateur (20) + modules HTTP + agents chat/fusion/discover |
| Extraction outils | `tool_extract.py` — parse `TOOL_CALL: {...}` / fences JSON depuis le texte généré |
| Outil `propose_plan` | Plan structuré sans exécution |
| `list_agents` scopes | `all` \| `orchestrator` \| `http_modules` \| `domain` \| `run_agent_capable` |
| Tests | `tests/test_foundation_a10_6_reasoning.py` (21 ; 1 OLMo réel gated) |
| Limite honnête | Seuls les agents orchestrateur sont exécutables via `run_agent` |
| Preuves | `%LOCALAPPDATA%\omni-olmo\Olmo-3-7B-Instruct\omni_meta\a106_*.json` |
