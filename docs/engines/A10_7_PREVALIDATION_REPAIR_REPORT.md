# A10.7 — Rapport de réparation préalable (pré-validation)

**Date :** 2026-12-08  
**HEAD :** `60fe39a` (`main`, ahead 2 vs origin)  
**Backup ciblé :** `%TEMP%\omni_a107_preval_backup_20261208_090058`  
**Charge réelle OLMo :** **non lancée** dans cette étape (arrêt volontaire avant scénarios réels complets).

## Cause des erreurs

| Problème | Cause | Correction |
| --- | --- | --- |
| `test_foundation_a10_3_artifacts.py` IndentationError L2 | Fichier tronqué/corrompu (imports orphelins) | Fichier déjà reconstruit sur interfaces `artifacts` / `inventory` ; re-vérifié syntaxe OK |
| A10.2 `weights_complete=false` / `model_downloaded=false` | Assertions d’avant A10.3 | Distinguer présence disque ≠ chargé ≠ connecté ≠ inférence |
| Load accidentel en unittest | `probe_model_load` possible si `OMNI_OLMO_ALLOW_EXPERIMENTAL_LOAD` reste dans l’env | `setUp` A10.2/A10.3/A10.7 simulés **retirent** les flags expérimentaux |
| Gate réel A10.7 trop faible | Seulement `CALL_IN_CYCLE` | Exige **aussi** `OMNI_OLMO_ALLOW_EXPERIMENTAL_LOAD=1` |

## Fichiers touchés

- `tests/test_foundation_a10_3_artifacts.py` — garde-fous env (pas de load expérimental)
- `tests/test_foundation_a10_2_runtime.py` — assertions honnêtes + rename test load
- `tests/test_foundation_a10_7_validation.py` — labels simulé/réel + double gate

Aucun poids OLMo modifié. FUNET non touché. Pas de push.

## Artefacts (sans re-téléchargement, sans SHA complète 14 Go)

| Élément | Résultat |
| --- | --- |
| 3 shards présents | oui |
| Tailles = inventaire | 4969984976 / 4981161496 / 4644917240 — **ok** |
| Index safetensors | présent (29630 o) |
| Tokenizer files | présents |
| `verify_local_artifacts()` | `tokenizer_complete=true`, `weights_complete=true`, bytes=14596063712 |
| SHA-256 recalcul session | **non rejoué** (coût I/O) — table officielle toujours testée en A10.3 |
| Présence ≠ chargé | confirmé (pas de load expérimental) |

## Ressources

| Mesure | Valeur | Note |
| --- | --- | --- |
| RAM totale | **7,91 GiB** | |
| RAM libre (`FreePhysicalMemory`) | **~2,21 GiB** | **RAM disponible**, pas disque |
| Disque C libre | **~769 GiB** | |
| Processus `python` après suites | **0** | |
| Besoin modèle (réf. A10.4) | offload experimental, gen lente / risque crash | |

## Tests relancés (séparés, flags expérimentaux OFF)

| Suite | Ran | OK | Failed | Skipped | Exit |
| --- | ---: | ---: | ---: | ---: | ---: |
| Syntaxe A10.3 | — | OK | 0 | — | 0 |
| **A10.3** | 11 | 11 | 0 | 0 | 0 |
| **A10.2** | 10 | 10 | 0 | 0 | 0 |
| **A10.1** | 12 | 12 | 0 | 0 | 0 |
| **A10.5** | 18 | 17 | 0 | 1 (OLMo réel gated) | 0 |
| **A10.6** | 21 | 20 | 0 | 1 (OLMo réel gated) | 0 |
| **A10.7** | 9 | 8 | 0 | 1 (réel gated double flag) | 0 |

**Ne pas additionner** ces totaux comme une seule suite : tests distincts par module.

### Nature des skips

- A10.5 / A10.6 / A10.7 : tests **réels** ignorés faute de `OMNI_OLMO_CALL_IN_CYCLE` / (A10.7) aussi `ALLOW_EXPERIMENTAL_LOAD`.
- Suites simulées explicitement labellisées ; `call_olmo=False` ou propositions injectées.

## Script validation réelle (préparation, non exécuté)

`scripts/a107_real_cycle_validate.py` :

- syntaxe OK, `sys.path` OK ;
- utilise `get_adapter` / `collaborate` / `CognitiveSuperCore` ;
- pose `OMNI_OLMO_ALLOW_EXPERIMENTAL_LOAD` + `CALL_IN_CYCLE` ;
- **pas** de fake backend dans le scénario réel ;
- **non lancé** ici (attente validation humaine + FreeRAM ~2,2 GiB + crashes `0xC0000005` antérieurs).

## Résultats simulés vs réels

| Type | Statut |
| --- | --- |
| Simulé / structure / artefacts taille | **OK** (suites ci-dessus) |
| Inférence réelle / cycle réel A10.7 | **Non rejouée** dans cette mission de réparation |
| Ancien crash cycle réel | documenté dans `A10_7_FINAL_REPORT.md` — ne compte pas comme succès |

## Conditions restantes pour la validation réelle

1. Validation humaine de **ce** rapport.
2. RAM libre nettement plus haute ou fenêtre dédiée sans thrash.
3. Un seul scénario court via sous-processus (`a107_launch_minimal.py` / `a107_real_cycle_validate.py`) avec `ALLOW_EXPERIMENTAL_LOAD=1` + `CALL_IN_CYCLE=1` + contexte compact.
4. Preuve observable : `models_called`, `olmo_connected`, éventuellement `tool_requests_emitted_by_model`, sans crash natif.
5. Ne pas déclarer A10 entièrement validée tant que le cycle réel n’est pas démontré.

## Verdict de cette étape

**Réparation + tests ciblés sûrs : OK.**  
**A10 : non déclarée validée.**  
**Scénarios réels complets A10.7 : en attente d’examen humain.**
