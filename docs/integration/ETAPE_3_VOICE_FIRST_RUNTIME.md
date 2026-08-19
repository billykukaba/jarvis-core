# Étape 3 — Voice First Runtime

## Objectif

JARVIS Core devient le **cerveau vocal** : cycle d’écoute, wake word, STT/TTS
(contrat), continuité conversationnelle, directives pour FUNET.

FUNET garde uniquement micro / STT appareil / lecture TTS locale + exécution UI.

## Pipeline

```text
Utilisateur (voix)
  → STT appareil (FUNET)
  → JarvisClient.sendVoiceUtterance / sendTurn
  → /v1/jarvis/voice/*  (Voice Runtime Manager)
  → ConversationRuntime + Memory + process_jarvis_core
  → action + message + payload.voice
  → JarvisActionExecutor + flutter_tts (FUNET)
```

## Modules Core

| Module | Rôle |
|--------|------|
| `app/voice_runtime/manager.py` | Cycle session (idle → listen → process → speak) |
| `app/voice_runtime/stt_engine.py` | Normalisation ASR, fillers, accents |
| `app/voice_runtime/tts_engine.py` | Directives voix naturelle (+ Azure mock) |
| `app/voice_runtime/wake_word.py` | « Hey Jarvis », etc. |
| `app/voice_runtime/conversation.py` | Contexte multi-tours via Memory |
| `app/voice_runtime/router.py` | API `/v1/jarvis/voice/*` |

## API publique

- `POST /v1/jarvis/voice/session/start`
- `GET /v1/jarvis/voice/session/{userId}`
- `POST /v1/jarvis/voice/session/{userId}/stop`
- `POST /v1/jarvis/voice/session/{userId}/utterance`
- `POST /v1/jarvis/voice/wake/check`
- `POST /v1/jarvis/voice/stt/recognize`
- `POST /v1/jarvis/voice/tts/synthesize`

`POST /v1/jarvis/turn` avec `source=funet_voice` ajoute aussi `payload.voice`.

## Comportements

| Cas | Comportement |
|-----|----------------|
| Compris | Exécute + message + `speak=true` |
| Incompris | `UNKNOWN` + message d’aide (jamais silencieux) |
| Ambigu | `CLARIFY` + question |
| Wake seul | Accusé « Je vous écoute » |
| Always-on | Phase `standby` préparée (écoute basse conso côté host) |

## Tests

- `tests/test_voice_runtime_etape3.py`
- `tests/test_voice_commands_etape3.py` (commandes)
- `scripts/etape3_voice_runtime_probe.py` (serveur live)
- FUNET : `test/jarvis/voice_client_etape3_test.dart`
