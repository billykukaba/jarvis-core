# État de référence A7 — Autonomie et collaboration

| Capacité | Statut | Note |
| --- | --- | --- |
| `SovereignRuntime` (décomposition, agents, pause/reprise, firewall) | VALIDÉ TECHNIQUEMENT (réutilisé) | `app/sovereign_autonomy/` |
| `AgentOrchestrator` 20 agents / délégation / coordination | VALIDÉ TECHNIQUEMENT (réutilisé) | Inchangé |
| `MissionEngine` + cycle cognitif unique | VALIDÉ TECHNIQUEMENT (réutilisé) | Inchangé |
| Pont cycle `AutonomyAssist` / signal `autonomy` | VALIDÉ TECHNIQUEMENT | `app/collaboration/` |
| HITL / permissions / blocage actions externes | VALIDÉ TECHNIQUEMENT | Aucune exécution externe sans grant |
| Reprise après interruption / correction d’échec agent | VALIDÉ TECHNIQUEMENT (réutilisé) | pause/resume + fallback orchestrateur |
| File d’attente distribuée (Celery, Prefect…) | NON AJOUTÉ | Inutile ; runtime local existant |
| Actions irréversibles réelles (publier, payer, supprimer compte) | NON VALIDÉ (volontairement bloqué) | `executed_external` reste faux sans autorisation |

A7 n’est **pas** une autonomie aveugle. La collaboration multi-agents réelle passe par l’orchestrateur existant ; le pont A7 expose suivi et contrôle humain sur le cycle.
