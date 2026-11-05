# État de référence A10 — Foundation Model (OLMo)

**A10 n’est pas terminé.** Les poids n’ont pas été téléchargés ; aucune inférence réelle n’a été validée.

| Capacité | Statut | Note |
| --- | --- | --- |
| Variante cible `allenai/Olmo-3-7B-Instruct` | IDENTIFIÉE | Apache-2.0 (carte HF) |
| Inventaire poids / tokenizer / stages | DOCUMENTÉ | BF16 ≈ 13,6 Go (3 shards) |
| Adaptateur `OlmoAdapter` | VALIDÉ TECHNIQUEMENT (contrat) | Backend `unavailable` par défaut |
| Pont cycle `foundation_model` | VALIDÉ TECHNIQUEMENT | Signal + routeur `omni_foundation_olmo` |
| Gate matériel | VALIDÉ TECHNIQUEMENT | Chargement **refusé** sur cette machine |
| `llm_gateway` / `model_router` | BRANCHÉS (non connectés) | `olmo_connected=false` |
| Téléchargement des poids | NON FAIT | Confirmation humaine + machine adaptée requises |
| Inférence réelle OLMo | NON VALIDÉE | Pas de torch/transformers installés |
| Collaboration outils agents | CONTRAT PRÊT | Aucun outil exécuté par OLMo |
| Azure | NON CONNECTÉ | Volontaire |

## Matériel mesuré (cette machine)

| Ressource | Valeur mesurée |
| --- | --- |
| OS | Windows 10 (10.0.17763) |
| Python | 3.11.9 |
| RAM totale | ≈ 7,91 Go |
| Disque libre | ≈ 785 Go |
| GPU | NVIDIA GeForce GT 740M, **2048 MiB** VRAM, driver 376.54 |
| iGPU | Intel HD Graphics 4600 |
| torch / transformers / vLLM / llama_cpp | Absents |

**Conclusion :** un 7B BF16 (~13,6 Go) ne peut pas être chargé ici. Même un Q4 CPU reste risqué avec OMNI sur 8 Go RAM. Pas de téléchargement automatique.

## Tests exécutés (cette session)

| Suite | Résultat |
| --- | --- |
| `tests.test_foundation_olmo_a10` (4) | OK |
| `tests.test_engines` + `tests.test_engines_a8` | OK |
| `tests.test_privacy_a9` | OK |
| Total batch | **24/24 OK** |
| Inférence réelle OLMo | **Non exécutée** (`olmo_connected=false`) |
| Téléchargement poids | **Non effectué** |

Référence détaillée : `docs/engines/OLMO_INTEGRATION.md`.
