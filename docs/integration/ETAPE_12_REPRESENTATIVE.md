# Étape 12 — AI Representative Mode

**Port live de validation :** `127.0.0.1:8009`

## Objectif

JARVIS Core devient le représentant intelligent de l'utilisateur dans FUNET,
uniquement dans les limites d'autorisations explicites, révocables, avec
Human Override prioritaire.

FUNET reste client / UI uniquement.

## Modules (`app/representative/`)

| Module | Rôle |
|--------|------|
| Representative Engine | Coordination |
| Delegation Engine | Délégations explicites / révocables |
| Permission Manager | Niveaux deny / propose / assist / auto |
| Smart Decision Support | Proposition + confirmation |
| Autonomous Task Runner | Tâches traçables, interrompables (`executed=false` côté Core) |
| Personal Representation Context | Mémoire / prefs / surface |
| Human Override | Interrupt / revoke |
| Explainability Engine | Pourquoi / contexte / permissions |
| Suite + Router | `/v1/jarvis/representative/*` |

## Contrats

- `autoApplied=false` toujours
- Aucune action hôte irréversible dans Core
- `hostAction` suggéré pour FUNET après validation
- Isolation par `userId`
- `consentStore` pour persistance mémoire

## Évolutivité

Architecture modulaire prête pour nouveaux types de délégation, assistants
spécialisés et politiques de permission sans refonte du cœur.
