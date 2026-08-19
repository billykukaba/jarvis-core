# Rapport — Étape 3 Voice First Runtime

**Date :** 2026-08-06  
**Propriétaire vocal :** JARVIS Core uniquement  
**Serveur live :** `uvicorn app.main:app --host 127.0.0.1 --port 8000`

## Conclusion

**Étape 3 Voice First Runtime livrée** : cycle vocal, wake word, STT/TTS (contrat), conversation contextuelle, API publique, client FUNET sans moteur vocal métier.  
Latences utterance observées **~6–20 ms** côté Core (hors micro appareil).

---

## Voice Runtime

| Module | Statut |
|--------|--------|
| `app/voice_runtime/manager.py` | OK — session start/stop/utterance |
| `app/voice_runtime/conversation.py` | OK — Memory + follow-ups Flow/tendances |
| `app/voice_runtime/router.py` | Monté `/v1/jarvis/voice/*` |
| `engine_registry.voice_runtime_manager` | Enregistré → `process_jarvis_core` |
| Always-on | Phase `standby` préparée (écoute basse conso = host) |

Fonctionnement : idle → standby/listening → processing → speaking/clarifying → listening.

## Speech To Text

- Engine Core : normalisation fillers (`euh`, `hum`), accents ASCII, message si vide.
- Précision : dépend du STT appareil (chemin latence) ; Core nettoie le transcript.
- Tests : fillers → `ouvre chat` ; empty → message jamais silencieux.
- Live : `POST /v1/jarvis/voice/stt/recognize` OK.

## Text To Speech

- Directives `speak` / `interruptible` + Azure Speech mock.
- Host joue via `flutter_tts` (Web/Android).
- Live synthesize « Flow est ouvert. » → `speak=true`, latence mock ~0 ms.

## Wake Word

- Phrases : « Hey Jarvis », « Ok Jarvis », « Dis Jarvis », « Bonjour/Bonsoir Jarvis », « Jarvis ».
- Accusé : « Oui ? Je vous écoute. »
- Live `wake/check` : **wakeDetected=true**.

## FUNET

| Capacité | Validé |
|----------|--------|
| Client `sendVoiceUtterance` / session / wake | Oui (façade HTTP) |
| Directives `payload.voice` | Oui (`shouldSpeak` / `shouldListenAfter`) |
| Pipeline `RealtimeConversationEngine` | Branche Voice Runtime après commande rapide |
| Pas de cerveau STT/TTS/wake dans FUNET | Oui |
| Actions Home / Flow / Chat | Live Core OK |
| Publier / chercher (clarify) | Live Core OK |

Tests Flutter : `test/jarvis/voice_client_etape3_test.dart` — **passed**.

## Performance (live probe)

| Cas | Latence Core | Action |
|-----|--------------|--------|
| ouvre home | ~9–20 ms | OPEN_HOME |
| ouvre flow | ~6–9 ms | OPEN_FLOW |
| ouvre chat | ~7–17 ms | OPEN_CHAT |
| publie / cherche | ~8–14 ms | CLARIFY + message |
| nonsense | ~6 ms | CONVERSATION + message (jamais silencieux) |

## Tests réalisés

- `pytest tests/test_voice_runtime_etape3.py tests/test_voice_commands_etape3.py` → **22 passed**
- `scripts/etape3_voice_runtime_probe.py` → **6/6** avec serveur démarré
- `flutter test test/jarvis/voice_client_etape3_test.dart` → **passed**
- Devices : Chrome (web) + Windows ; **pas d’émulateur Android** dans cette session

## Plateforme

| Plateforme | Statut |
|------------|--------|
| JARVIS Core API | Validé live |
| FUNET Web (Chrome) | `flutter run -d chrome` lancé (attente debug service Chrome longue) ; client unit test OK |
| FUNET Windows | Build bloqué (Visual Studio 2019 absent) |
| Mobile Android | Non connecté — même client HTTP + `FunetApiEndpoints` (10.0.2.2 / dart-define) |

## Critères

| Critère | Résultat |
|---------|----------|
| Écoute + réponse | Oui |
| Jamais silencieux | Oui |
| Commandes rapides | Oui (< 20 ms Core) |
| Contexte conversation | Oui (Memory + follow-up Flow) |
| Contrôle FUNET par voix | Oui (actions Core) |
| Web + Mobile testés | Web oui ; Mobile device absent cette session |
| Serveurs lancés + preuve | Oui (uvicorn + probe + contract voice) |

## Docs

- `jarvis_core/docs/integration/ETAPE_3_VOICE_FIRST_RUNTIME.md`
- `funet/docs/jarvis/bible/ETAPE_3_VOICE_FIRST_RUNTIME.md`
