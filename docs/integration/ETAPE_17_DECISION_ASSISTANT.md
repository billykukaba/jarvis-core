# Étape 17 — Decision Assistant Engine

**Port live :** `127.0.0.1:8014`

## Anti-doublon

Extension de `app/decision/` (DecisionEngine legacy conservé pour Brain).

- Intelligence : `decision_core.DecisionAssistantCore`
- Compose Memory + Goal Collaboration + Creator (bind registry)
- Ne remplace pas goals / creator / social / representative HITL

## Règle humaine

`autoApplied=false` · `needsUserChoice=true` · `neverAutoExecute=true`

JARVIS propose et explique — l'utilisateur décide.

## API publiques

- `POST /v1/jarvis/decision/analyze`
- `POST /v1/jarvis/decision/options`
- `POST /v1/jarvis/decision/consequences`
- `POST /v1/jarvis/decision/recommend`
- `POST /v1/jarvis/decision/explain`
- `POST /v1/jarvis/decision/choose`
- `POST /v1/jarvis/decision/history`
- `POST /v1/jarvis/decision/feedback`
- `POST /v1/jarvis/decision/assist`
