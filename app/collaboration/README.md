# A7 — Autonomie et collaboration

Propriétaire : OMNI Core.

Cette façade relie `SovereignRuntime`, `AgentOrchestrator` (20 agents) et le cycle cognitif unique. Elle ne crée ni second orchestrateur, ni seconde mémoire, ni second cycle.

## Entrée

`AutonomyAssist` / `assist_mission` → `SovereignRuntime` (même mémoire) → signal `autonomy` → `CognitiveSuperCore.run_sync`.

Sans searcher injecté, l’orchestrateur existant reçoit des notes `local://omni/prepare` (pas une recherche web inventée).

## Limites

- Les actions externes (publier, envoyer, supprimer, payer) restent bloquées sans permission / confirmation.
- `executed_external` et `claimed_success` suivent la vérité de `sovereign_autonomy`.
- Aucun moteur de file d’attente externe (Celery, Prefect…) n’est ajouté.
- Un appel cycle seul (`Statut de la mission…`) produit un **aperçu** HITL, pas une exécution.

## Licence

Code propriétaire OMNI. Aucun poids de modèle externe n’est téléchargé ici.
