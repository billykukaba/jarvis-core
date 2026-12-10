# État de référence A10 — Foundation Model (OLMo)

**A10.4 VALIDÉ TECHNIQUEMENT (lent / expérimental)** sur host ≤8 GiB via `cpu_disk_offload`.  
**A10.5 IMPLÉMENTÉ (collaboration)** — boucle propose→parse→A9→exécute via cycle unique.  
**A10.6 IMPLÉMENTÉ (raisonnement / intentions / orchestration).**  
**A10.7 VALIDATION : partielle** — crash natif `0xC0000005` sur gen réelle dans le cycle ; voir `A10_7_FINAL_REPORT.md`.  
**Gate BF16 :** toujours **REFUSÉ** (non contourné).  
**A11 :** ne pas démarrer.

| Capacité | Statut | Note |
| --- | --- | --- |
| Variante `allenai/Olmo-3-7B-Instruct` | IDENTIFIÉE | Apache-2.0 ; rev `6e5971d9…` |
| Runtime | Transformers 4.57.6 + torch 2.7.1+cpu | CUDA=false |
| Tokenizer / poids locaux | OK | 3 shards SHA-256 |
| Stratégie retenue | **`cpu_disk_offload`** | `OMNI_OLMO_ALLOW_EXPERIMENTAL_LOAD=1` |
| Chargement / inférence A10.4 | **OK** | FR/EN/explain (lent) |
| Boucle collaborative A10.5 | **OK** | Moteurs/agents réels ; propositions injectées ou modèle |
| Raisonnement / intent / plan A10.6 | **OK (déterministe + contexte OLMo)** | `reasoning.py` ; plan ≠ autorisation |
| Extraction outils depuis texte OLMo | **OK** | `tool_extract.py` + prompt `TOOL_CALL:` |
| Catalogue outils | Étendu | + `propose_plan` ; `list_agents` multi-scope |
| `olmo_connected` | **true seulement après gen OK + models_called** | false sans appel modèle |
| `cycle_integration_validated` | **true après boucle parse/auth/exécute (ou blocage A9)** | via `collaboration.py` + `run_sync` |
| 35 moteurs « tous opérationnels » | **NON** | 7 stubs + 2 fondation non chargés + 2 gated |
| Agents orchestrateur | **20** | `run_agent` / scénarios |
| Écosystème agents découvert | **>20** | orchestrateur + modules HTTP + pipelines domain |
| 110 profils | Catalogue communication | **pas** 110 processus |
| Azure | NON | volontaire |

## Sous-étapes

| Id | Statut |
| --- | --- |
| A10.1–A10.5 | Faits |
| A10.6 | **Fait techniquement** |
| A10.7 | **Partiel** — crash gen réelle cycle ; rapport `A10_7_FINAL_REPORT.md` |
| A11 | **Ne pas démarrer** |

## Modules A10.5–A10.6

| Module | Rôle |
| --- | --- |
| `collaboration.py` | Boucle collaborative + plan seed + anti-boucle |
| `ecosystem_inventory.py` | Inventaire moteurs + sous-ensemble 20 + lien écosystème |
| `agent_discovery.py` | Inventaire **complet** agents (pas de plafond 20) |
| `reasoning.py` | Intent + plan structuré |
| `tool_extract.py` | Outils émis dans le texte OLMo |
| `cycle_bridge.py` | Pont vers `run_sync` |
| `tests/test_foundation_a10_6_reasoning.py` | Tests A10.6 (simulés + fake gen + OLMo gated) |

Preuves : `%LOCALAPPDATA%\omni-olmo\Olmo-3-7B-Instruct\omni_meta\a106_*.json`
