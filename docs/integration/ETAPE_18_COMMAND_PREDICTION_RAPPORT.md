# Étape 18 — Command Prediction — Rapport

## Validation

**Étape 18 validée** — prédiction centralisée, proactive sans intrusion, sans auto-exécution.

## Architecture

```
FUNET event / contexte
        ↓
CommandPredictionEngine
  Memory + HabitEngine (+ Proactive legacy)
        ↓
timing / anti-intrusion
        ↓
suggestion (+ prepare)
        ↓
Utilisateur accepte / refuse
        ↓
Action Engine (si confirmation)
```

## Fichiers principaux

### Core
- `app/command_prediction/prediction_core.py`
- `app/command_prediction/engine.py`
- `app/command_prediction/public_router.py`
- `engine_registry` / `main` / `PUBLIC_HTTP_ENDPOINTS`
- `tests/test_command_prediction_etape18.py`
- `scripts/etape18_command_prediction_probe.py`

### FUNET
- `JarvisPredictionAssistResponse` + client façades
- `test/jarvis/prediction_client_etape18_test.dart`

## Tests

- pytest `test_command_prediction_etape18.py` : **9 passed**
- Live probe `:8015` : **9/9 OK**
- Flutter `prediction_client_etape18_test.dart` : **passed**
- `flutter build web` (JARVIS `:8015`) : **OK**

## Port

`127.0.0.1:8015` (uvicorn `app.main:app`)
