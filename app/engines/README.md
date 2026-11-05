# A8 — Moteurs, API, connecteurs

Propriétaire : OMNI Core.

Couche de consolidation autour de `registry.py` (35 moteurs logiques) et des adaptateurs A5 déjà isolés. Aucun second orchestrateur, aucune seconde mémoire, aucun second cycle.

## Surfaces

- `list_engines` / `run_engine` — catalogue logique local
- `health_report` — santé logique + adaptateurs (Vosk, OCR, vision, WebRTC)
- `ConnectorGate` — préparation FUNET / externe sans appel socket en A8
- `audit_log` — journal technique avec rédaction
- `secrets_status` — présence de variables d’environnement, jamais les valeurs
- Routes HTTP `/engines/*`

## Limites

- Azure / LLM cloud restent `not_connected`
- Les connecteurs n’ouvrent pas de socket distant en A8
- `light=true` (défaut) n’exécute pas la sonde PowerShell Hortense
