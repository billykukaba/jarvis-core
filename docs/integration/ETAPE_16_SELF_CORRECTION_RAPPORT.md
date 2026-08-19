# Étape 16 — Self Correction Engine — Rapport

## Validation

**Étape 16 validée** — Self Correction centralisé dans JARVIS Core, sans doublon.

## Architecture finale

```
Understanding → Intent → Action Engine
                              ↓
                    report_result (échec)
                              ↓
              SelfCorrectionEngine.core (SelfCorrectionCore)
                              ↓
              detect → verify_after → recover → CLARIFY + message
```

| Couche | Rôle |
|--------|------|
| `SelfCorrectionCore` | Detect / verify / recover / feedback / diagnose |
| `SelfCorrectionEngine` | Façade + CRUD legacy |
| `AdvancedActionEngine` | Injecte correction ; `report_result` unifié |
| Memory | Aliases `intent.alias.*` (consent) |
| FUNET | Client mince HTTP uniquement |

## Modules améliorés (pas de nouveau cerveau)

- `app/self_correction_engine/` — extended (stub → intelligence)
- `app/action_engine/engine.py` — failure path → Self Correction
- `app/services/engine_registry.py` — wiring memory + correction
- `app/public_api/schemas.py` — endpoints publics

## Fichiers principaux

### JARVIS Core
- `app/self_correction_engine/correction_core.py`
- `app/self_correction_engine/self_correction_engine_engine.py`
- `app/self_correction_engine/public_router.py`
- `app/action_engine/engine.py`
- `app/main.py`
- `tests/test_self_correction_etape16.py`
- `scripts/etape16_self_correction_probe.py`
- `docs/integration/ETAPE_16_SELF_CORRECTION.md`

### FUNET (host only)
- `lib/core/jarvis/jarvis_models.dart` — `JarvisCorrectionAssistResponse`
- `lib/core/jarvis/jarvis_api_client.dart` — HTTP façades
- `lib/core/jarvis/client/jarvis_client.dart`
- `test/jarvis/correction_client_etape16_test.dart`

## Garde-fous

- `autoApplied=false`
- Jamais silencieux après échec
- Pas de rewrite autonome permissions / sécurité / données critiques
- Learning aliases uniquement avec `consentStore`

## Tests

- pytest `test_self_correction_etape16.py` : **9 passed**
- Live probe `:8013` : **7/7 OK** (detect, assist, feedback, actions/result, verify-after, diagnose, recover)
- Flutter `correction_client_etape16_test.dart` : **passed**
- `flutter build web` (JARVIS `:8013`) : **OK** (`build/web`)

## Port live

`127.0.0.1:8013` (uvicorn `app.main:app`)
