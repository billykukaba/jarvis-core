# Rapport A10.7 — Validation finale OLMo 3 7B Instruct

**Commit de départ :** `60fe39a039198f984e7cd2f12a3654caa11f44a1`  
**Branche :** `main` (ahead 2 vs origin, modifications A10 locales non poussées)  
**Verdict A10 :** **partiellement validée** — ne pas déclarer A10 entièrement terminée.  
**A11 :** non démarrée.

## Résumé exécutif

L’architecture A10.1–A10.6 est cohérente et les suites simulées pertinentes passent.  
Une tentative **réelle** d’OLMo dans le cycle collaboratif (A10.7) a :

1. chargé le modèle via `cpu_disk_offload` (~8,5 min) ;
2. démarré une génération greedy ;
3. **crashé en violation d’accès native** `0xC0000005` / exit `3221225477` — même classe d’échec qu’A10.4 sous sampling / contexte lourd.

Les générations adapter réussies d’A10.4 (prompts très courts) restent la meilleure preuve de gen réelle hors cycle complet.  
Le critère « OLMo réel dans le cycle + outil émis + exécuté + réinjecté + poursuite » **n’est pas démontré** dans cette session A10.7.

## Audit architecture

| Étape | État code | Preuve session |
| --- | --- | --- |
| A10.1 contrats / parse / contexte | Présent | Suites A10.1 OK (12) |
| A10.2 runtime | Présent | Tests A10.2 mis à jour (poids A10.3 présents ≠ échec) |
| A10.3 artefacts | Présents disque + SHA | Fichier test A10.3 **restauré** (était corrompu / IndentationError) |
| A10.4 load/infer | `cpu_disk_offload` | Rapport `a104_final_report.json` (France/Blue/FUNET) |
| A10.5 collaboration | Présent | Suite A10.5 OK |
| A10.6 reasoning / discovery / extract | Présent | Suite A10.6 OK ; inventaire 89 |

## État réel du modèle

| Indicateur | Valeur |
| --- | --- |
| Présent disque | oui (3 shards + tokenizer) |
| Chargé (tentative A10.7) | oui (shards 100 %) |
| Gen réelle courte A10.4 | oui (historique) |
| Gen réelle dans cycle A10.7 | **crash natif** après début generate |
| `olmo_connected` (cycle A10.7) | **false** (pas de gen OK) |
| `tool_requests_emitted_by_model` (cycle réel) | **non démontré** |
| `cycle_integration_validated` (simulé) | true |
| `cycle_integration_validated` (réel complet) | **non démontré** |

## Scénarios réels exécutés

| Id | Résultat |
| --- | --- |
| `simple_no_tool` via `a107_real_cycle_validate.py` | Load OK → generate → **AV 0xC0000005** |
| Suite complète multi-scénarios | **Non atteinte** (crash scénario 1) |
| Relance minimale compacte | Lancée / machine saturée — à rejouer hors thrash |

Correctifs appliqués pendant A10.7 (à retester) :

- génération greedy + `GenerationConfig` sans temperature/top_p ;
- `OMNI_OLMO_COMPACT_CONTEXT` (catalogue/digest réduits) ;
- `max_new_tokens` configurable (`OMNI_OLMO_MAX_NEW_TOKENS`) ;
- cache inventaire agents ;
- script isolé `scripts/a107_launch_minimal.py`.

## Tests

| Suite | Résultat |
| --- | --- |
| A10.7 simulé | OK (réel gated skip) |
| A10.6 | OK |
| A10.5 + A10.1 | OK |
| A9 `test_privacy_a9` | OK (10) |
| A10.3 | fichier restauré — à confirmer vert après reload |
| A10.2 | assertions obsolètes corrigées (weights peuvent être complets) |
| Cycle réel OLMo | **ÉCHEC natif** |

## Inventaire agents (re-vérifié)

89 = 20 orchestrateur (`run_agent`) + 27 modules HTTP + 42 pipelines domain.  
110 profils ≠ processus.

## Sécurité A9

Protections actives dans les tests simulés : authorize, untrusted results, isolation, blocage `funet_action_propose` sans grant.  
Non désactivées pour les essais réels.

## Performances (mesures)

| Mesure | Valeur |
| --- | --- |
| Load offload A10.7 | ~508 s (shards) |
| Free RAM au lancement | ~2,0–2,4 GiB |
| Gen cycle (contexte large) | crash avant fin |
| Gen A10.4 courte | ~10–18 min / prompt (historique) |

## Licences (vérifiées / documentées)

| Composant | Licence |
| --- | --- |
| Poids OLMo 3 7B Instruct | Apache-2.0 (carte HF) |
| transformers / accelerate / safetensors / tokenizers / huggingface_hub | Apache-2.0 |
| torch | BSD-3-Clause |

## Fichiers créés / modifiés (A10.7)

- `tests/test_foundation_a10_7_validation.py`
- `tests/test_foundation_a10_3_artifacts.py` (restauration)
- `tests/test_foundation_a10_2_runtime.py` (assertions honnêtes)
- `scripts/a107_real_cycle_validate.py`, `a107_minimal_real_infer.py`, `a107_launch_minimal.py`
- `backends/transformers_backend.py` (greedy + GenerationConfig)
- `controlled_context.py` / `adapter.py` / `collaboration.py` / `agent_discovery.py`
- `docs/engines/A10_7_FINAL_REPORT.md`, statut A10 à aligner

## Problèmes résiduels / risques

1. Stabilité native generate sous `cpu_disk_offload` + contexte cycle (même greedy).
2. Host ≤8 GiB : thrashing / crashes pendant validation lourde.
3. Émission fiable de `TOOL_CALL` par OLMo réel non prouvée dans le cycle.
4. Ne pas lancer de load expérimental depuis les tests unitaires sans isolation.

## Décision

**A10 = partiellement validée.**  
Pour une validation complète il reste au minimum :

1. Gen réelle stable via adaptateur avec contexte compact (sous-processus).
2. Au moins un `TOOL_CALL` réellement émis, parsé, autorisé A9, outil exécuté, résultat réinjecté.
3. Suites A10.2/A10.3 vertes après corrections.
4. Rapport de preuves JSON sous `omni_meta/a107_*.json` sans crash.

**Arrêt :** pas d’A11 tant que validation humaine de ce rapport.
