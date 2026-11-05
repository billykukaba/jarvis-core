# État de référence A8 — Moteurs, API, connecteurs et tests

| Capacité | Statut | Note |
| --- | --- | --- |
| Registre logique 35 moteurs / 6 groupes | VALIDÉ TECHNIQUEMENT (réutilisé) | `app/engines/registry.py` |
| Intégration `serve` / AgentTask | VALIDÉ TECHNIQUEMENT (réutilisé) | `app/engines/integration.py` |
| Santé unifiée logique + adaptateurs | VALIDÉ TECHNIQUEMENT | `app/engines/health.py` |
| Connecteur gate FUNET / externe | VALIDÉ TECHNIQUEMENT | Prépare seulement ; aucun socket distant |
| Journal technique rédigé | VALIDÉ TECHNIQUEMENT | `app/engines/audit_log.py` |
| Secrets : présence sans valeurs | VALIDÉ TECHNIQUEMENT | `app/engines/secrets.py` |
| API HTTP `/engines/*` | VALIDÉ TECHNIQUEMENT | `app/engines/router.py` |
| Matrice compatibilité A1–A8 | VALIDÉ TECHNIQUEMENT (imports) | Pas une validation physique |
| Azure / LLM cloud | NON CONNECTÉ | Volontaire |
| Connecteurs tiers réels (HTTP distant) | NON VALIDÉ | Gate bloque / prépare localement |
| Sonde Hortense lourde dans health light | NON EXÉCUTÉE par défaut | `light=true` |

A8 consolide ; elle ne remplace pas A1–A7. Aucun second orchestrateur / mémoire / cycle.
