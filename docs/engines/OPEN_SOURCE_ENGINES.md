# Moteurs locaux A5

Inventaire des moteurs utilisés pour la voix, la vision et les appels.
Aucun de ces fichiers n’est envoyé vers un service externe. Le code FUNET et OMNI n’est pas publié par cette intégration.

## Retenus

| Moteur | Version visée | Dépôt | Licence code | Licence modèle | Rôle | Modification |
| --- | --- | --- | --- | --- | --- | --- |
| Vosk | paquet Python `vosk` 0.3.45 | https://github.com/alphacep/vosk-api | Apache-2.0, fichier `COPYING` du dépôt. La métadonnée du wheel indique `UNKNOWN` | — | Reconnaissance locale d’un WAV déjà capturé par FUNET | Aucune. Adaptateur `app/cognitive_super_core/engines/open_stt.py` |
| vosk-model-small-fr-0.22 | 41 Mo | https://alphacephei.com/vosk/models | — | Apache-2.0 | Français, CPU, faible latence | Aucune. Hors dépôt, `%LOCALAPPDATA%\omni-vosk\` |
| vosk-model-small-en-us-0.15 | 40 Mo, optionnel | https://alphacephei.com/vosk/models | — | Apache-2.0 | Anglais si le dossier est présent | Non téléchargé tant que le dossier n’existe pas |
| Tesseract + tessdata `fra` `eng` | déjà en place | https://github.com/tesseract-ocr/tesseract | Apache-2.0 | tessdata Apache-2.0 | OCR existant | Aucune |
| YuNet 2023mar | déjà en place | OpenCV Zoo | MIT pour le fichier modèle | MIT | Visages | Aucune |
| YOLOX-Nano ONNX | déjà en place | Megvii YOLOX | Apache-2.0 | Apache-2.0 | Objets | Aucune |
| Hortense / SAPI | voix Windows installée | composant du système | licence Microsoft, non redistribuée | — | Synthèse déjà validée et visèmes | Conservée. Non remplacée |
| aiortc | 1.15.0 | https://github.com/aiortc/aiortc | BSD 3-Clause | PyAV 17.1.0, wheel binaire | Boucle audio locale, un seul processus. TURN non configuré | Aucune. Adaptateur `engines/webrtc_media.py`. Ce n’est pas un appel entre deux appareils |

## Examinés et non intégrés

| Moteur | Licence | Motif |
| --- | --- | --- |
| vosk-model-small-fr-pguyot-0.3 | CC-BY-NC-SA-4.0 | Usage commercial non acquis |
| vosk-model-en-us-daanzu | AGPL | Écarté par défaut |
| vosk-model-small-en-us-zamia | LGPL-3.0 | Écarté par défaut |
| Whisper / faster-whisper | code MIT, poids MIT | Plus lourd pour une phrase courte. Non branché. `whisper_connected` reste faux |
| Piper | code MIT, voix variables | La voix validée reste Hortense. `piper_connected` reste faux |
| flutter_webrtc | MIT, bibliothèque native BSD | Non ajouté. Le lien Windows, Android et iOS reste indisponible. Le navigateur a déjà `RTCPeerConnection`, non exécuté dans cette session |

## Séparation

- Capture micro et caméra : FUNET, sur l’appareil.
- Reconnaissance du WAV appareil : adaptateur Vosk dans OMNI Core.
- Reconnaissance SAPI de `local_senses.py` : conservée pour les parcours déjà testés, dont le micro du serveur quand `listen` est vrai et qu’aucun audio appareil n’est fourni.
- Cycle, mémoire, agents : inchangés. Un tour appelle `run_sync` une fois.
- WebRTC : `call_signal.py` reste une boîte de signalisation. Un offer et un answer stockés laissent `webrtc_media` faux. Le transport audio n’est vrai que dans la boucle locale `webrtc_media.py`, sur une seule machine. La route `GET /cognitive_super_core/call/media_status` force `webrtc_media` et `two_devices` à faux pour l’UI. Sur le Web, `RTCPeerConnection` peut publier une offre ; Windows, Android et iOS restent sans peer média tant que `flutter_webrtc` n’est pas ajouté.

## Redistribution

Si l’application est distribuée avec le modèle français, joindre le texte Apache-2.0 et l’attribution Alpha Cephei présents dans le dossier du modèle. Ne pas joindre les modèles AGPL, LGPL ou CC-BY-NC listés ci-dessus.

## État A5 (stabilisation logicielle)

Référence détaillée : `docs/engines/A5_STATUS.md`.

| Module | Statut | Note |
| --- | --- | --- |
| A5-1 OCR | VALIDÉ TECHNIQUEMENT | Exiger `TESSDATA_PREFIX` + PATH Tesseract |
| A5-2 Vision → cycle | VALIDÉ TECHNIQUEMENT | PNG de test ≠ caméra physique |
| A5-3 YOLOX / YuNet | VALIDÉ TECHNIQUEMENT | Aucun second détecteur |
| A5-4 Lèvres | PARTIELLEMENT VALIDÉ | Simulations acceptées ; AudioPlayer réel reporté |
| A5-5 Vosk / WAV | PARTIELLEMENT VALIDÉ | WAV technique ≠ micro physique |
| A5-6 Caméra | PARTIELLEMENT VALIDÉ | Contrats OK ; UI physique reportée |
| A5-7 WebRTC | PARTIELLEMENT VALIDÉ | Signalisation + loopback ; pas deux appareils |

### WebRTC — réellement implémenté vs restant

| Couche | État |
| --- | --- |
| Signalisation offer/answer/ICE en mémoire | Implémentée (`call_signal.py`) |
| STUN (`stun:stun.l.google.com:19302`) | Documenté ; TURN non configuré |
| Flags honnêtes `media_status` | Implémentés (`webrtc_media` / `two_devices` toujours faux côté API publique) |
| Loopback audio aiortc (un processus) | Prototype de test uniquement |
| Peer navigateur `RTCPeerConnection` | Offre possible ; pas de second appareil validé |
| Peer Windows / Android / iOS | Absent (`flutter_webrtc` non ajouté) |
| Appel média entre deux appareils | Non implémenté / non validé |

## A6 — Social et créatif

Aucun nouveau moteur à poids n’a été ajouté pour A6.

| Examined | Licence | Décision |
| --- | --- | --- |
| spaCy `fr_core_news_sm` | LGPL-LR (modèle / corpus) ; spaCy MIT | Écarté : obligations LGPL-LR sur le modèle |
| Grands LLM locaux (type GGUF) | variables | Non nécessaires pour l’assistance locale A6 ; hors périmètre de cette mission |
| Modules déjà présents (`group_social`, `creative_intelligence`, `personality`, `personal_assistant`, Ghostwriter, Mediator) | code propriétaire OMNI | Réutilisés via `app/social_creative/` |

Référence : `docs/engines/A6_STATUS.md`.

## A7 — Autonomie et collaboration

Aucun nouveau moteur open source à poids n’a été ajouté pour A7.

| Examined | Licence | Décision |
| --- | --- | --- |
| Celery | BSD-3-Clause | Écarté : file distribuée inutile ; `SovereignRuntime` local suffit |
| Prefect | Apache-2.0 | Écarté : doublon d’orchestration / missions |
| Temporal SDK | MIT (client) ; serveur autre | Écarté : hors besoin V1 local |
| Modules déjà présents (`sovereign_autonomy`, `agent_ecosystem`, `MissionEngine`, cycle) | code propriétaire OMNI | Réutilisés via `app/collaboration/` |

Référence : `docs/engines/A7_STATUS.md`.

## A8 — Moteurs, API, connecteurs

Aucun nouveau moteur à poids n’a été ajouté pour A8. Consolidation du registre local et des adaptateurs déjà documentés (Vosk, Tesseract, YOLOX, YuNet, aiortc, Hortense/SAPI).

| Examined | Licence | Décision |
| --- | --- | --- |
| Celery / Redis broker | BSD / RSA | Écarté : hors besoin local A8 |
| OpenTelemetry SDK | Apache-2.0 | Écarté : journal local rédigé suffit ; pas de télémetrie externe |
| Sentry SDK | MIT (client) ; service SaaS | Écarté : envoi externe de diagnostics non autorisé |
| httpx / requests comme connecteur générique cloud | BSD / Apache | Non ajouté comme passerelle cloud ; gate locale seulement |
| Modules déjà présents (`app/engines/registry`, adaptateurs A5, security sovereign) | code propriétaire OMNI | Réutilisés et exposés via health / API / connectors |

Référence : `docs/engines/A8_STATUS.md`.

## A9 — Sécurité et confidentialité

Aucun moteur de sécurité à poids n’a été ajouté. Renforcement du code propriétaire existant + stdlib Python.

| Examined | Licence | Décision |
| --- | --- | --- |
| Keycloak | Apache-2.0 | Écarté pour A9 : IAM complet hors besoin ; `OMNI_API_TOKEN` optionnel |
| Vault / OpenBao | MPL-2.0 / BUSL | Écarté : secrets en variables d’environnement |
| OPA | Apache-2.0 | Écarté : `authorize` / `PermissionBoundary` déjà présents |
| `cryptography` (Fernet) | Apache-2.0 / BSD | Écarté pour A9 : scellement stdlib `hashlib`/`hmac` suffit ; pas de nouvelle dépendance |
| Modules (`sovereign_autonomy.security`, `app/privacy/*`, `engines.access`, `audit_log`) | propriétaire OMNI + PSF stdlib | Retenus / étendus |

## A10 — Foundation Model (OLMo 3 7B Instruct)

Aucun poids téléchargé dans le dépôt. Adaptateur propriétaire OMNI uniquement.

| Composant | Source | Licence | Décision A10 |
| --- | --- | --- | --- |
| Poids `allenai/Olmo-3-7B-Instruct` | Hugging Face Ai2 | Apache-2.0 (carte HF) | **Téléchargés + SHA-256 OK** ; load réel A10.4 via offload |
| Tokenizer / chat template | même dépôt HF | avec le modèle (Apache-2.0 annoncé) | **Locaux + testés** |
| Accelerate CPU/disk offload | Hugging Face | Apache-2.0 | **Retenu A10.4** (`OMNI_OLMO_ALLOW_EXPERIMENTAL_LOAD=1`) |
| bitsandbytes | Tim Dettmers | MIT | **Écarté** (CUDA requis ; torch CPU) |
| llama-cpp-python / GGUF | communauté | MIT (+ dérivé Apache-2.0) | Backend prêt ; **GGUF non téléchargé** |
| Dolma 3 / Dolci | Ai2 | à vérifier jeu par jeu | **Non intégrés** |
| OLMo-core / open-instruct / OLMo-Eval | GitHub allenai | souvent Apache-2.0 | Non vendored |
| Transformers 4.57.6 | PyPI / HF | Apache-2.0 | **Installé** (olmo3) |
| torch 2.7.1+cpu | download.pytorch.org | BSD-3-Clause | **Installé** — CUDA=false |
| huggingface_hub / safetensors / tokenizers | PyPI | Apache-2.0 | Installés |
| vLLM | GitHub vllm-project | Apache-2.0 | Écarté (GPU Kepler 2 Go) |

**A10.5 collaboration :** OLMo propose des outils (`list_engines` / `run_engine` / `list_agents` / `run_agent` / `multi_agent_collaborate`) ; parsing A10.1 + auth A9 ; exécution uniquement via le registre moteurs et `AgentOrchestrator` existants. Pas de second cycle. Inventaire honnête : 7 stubs `NOT_CONNECTED`, 2 fondation non chargés (`model_router` / `llm_gateway`), handlers disponibles pour le reste (dont gated).

**A10.6 reasoning :** intent + plans structurés (`reasoning.py`) ; extraction d’appels d’outils depuis le texte OLMo (`tool_extract.py`) ; discovery complète des agents (`agent_discovery.py`) sans plafond artificiel à 20 — le sous-ensemble orchestrateur reste 20 ; modules HTTP `*_agent` et agents domain (chat/fusion/discover) sont découverts mais ne passent pas par `run_agent` sauf s’ils sont aussi dans l’orchestrateur.

Références : `docs/engines/A10_STATUS.md`, `docs/engines/OLMO_INTEGRATION.md`.

Préparation A11–A18 :

| Candidat futur | Licence typique | Note roadmap |
| --- | --- | --- |
| Whisper / faster-whisper | MIT | A11 — comparer à Vosk |
| Piper | MIT + voix variables | A11 — Hortense reste validée Windows |
| Sentence Transformers | Apache-2.0 | A13 — vérifier datasets/poids |

Références A9 : `docs/engines/A9_STATUS.md`, `docs/engines/OMNI_MASTER_ROADMAP.md`.

## Environnement de test recommandé

```text
TESSDATA_PREFIX=%LOCALAPPDATA%\omni-tesseract\tessdata
PATH=C:\Program Files\Tesseract-OCR;%LOCALAPPDATA%\omni-nuget;%PATH%
Modèle Vosk FR=%LOCALAPPDATA%\omni-vosk\vosk-model-small-fr-0.22
```
