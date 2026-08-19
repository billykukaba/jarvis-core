# Séparation JARVIS ↔ FUNET — architecture d'intégration

## Objectif

```text
                 JARVIS CORE (serveur / cerveau / OS)
                              │
                     Public Integration API
                     (/v1/jarvis/turn, …)
                              │
                 ┌────────────┼────────────┐
                 │            │            │
                 ▼            ▼            ▼
            JarvisClient  App B Client  App C Client
                 │
                 ▼
               FUNET (UI)
```

## Flutter (FUNET — client)

| Couche | Emplacement |
|--------|-------------|
| Client public HTTP | `lib/core/jarvis/client/jarvis_client.dart` |
| Transport | `lib/core/jarvis/jarvis_api_client.dart` |
| Action executor | `lib/core/jarvis/jarvis_action_executor.dart` |
| Adapter navigation | `lib/core/jarvis/integration/` |
| Runtime offline | `lib/core/jarvis/funet_jarvis_runtime.dart` (fallback) |
| Contrats host + fallback on-device | `packages/jarvis_sdk/` |

## Python (JARVIS Core — serveur)

| Couche | Emplacement |
|--------|-------------|
| Integration API | `app/public_api/` → `/v1/jarvis/*` |
| Core façade | `app/jarvis_core/core_engine.py` |
| Host FUNET | `app/hosts/funet/adapter.py` |
| Compat | `/jarvis/core`, `/jarvis/assistant`, `/jarvis/command`, `/chat/*` |

## Règle de non-couplage

- FUNET ne parle à JARVIS que via **JarvisClient** / codes d'action.
- JARVIS Core n'importe jamais les pages / widgets FUNET.
- `jarvis_sdk` n'est **pas** le serveur : contrats + offline uniquement.
- Doc Étape 2 : `docs/jarvis/bible/ETAPE_2_COMMUNICATION_ARCHITECTURE.md`
