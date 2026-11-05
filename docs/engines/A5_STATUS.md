# État de référence A5 — Voice, Avatar & Vision

Document de stabilisation logicielle. Les tests physiques globaux sont reportés après A1–A9.
Distinction stricte : VALIDÉ TECHNIQUEMENT · PARTIELLEMENT VALIDÉ · NON VALIDÉ.

## Résumé

| Module | Statut logiciel | Physique |
| --- | --- | --- |
| A5-1 OCR Tesseract | VALIDÉ TECHNIQUEMENT | Reporté |
| A5-2 Texte visuel → cycle | VALIDÉ TECHNIQUEMENT | Reporté |
| A5-3 YOLOX-Nano + YuNet | VALIDÉ TECHNIQUEMENT | Reporté |
| A5-4 OmniSpeechClock | PARTIELLEMENT VALIDÉ (simulations OK ; AudioPlayer réel hors harness) | Reporté |
| A5-5 Micro FUNET + Vosk | PARTIELLEMENT VALIDÉ (WAV/Vosk/contrat OK ; micro physique reporté) | Reporté |
| A5-6 Caméra FUNET | PARTIELLEMENT VALIDÉ (contrats + code Windows/Web ; aperçu UI non mesuré ici) | Reporté |
| A5-7 WebRTC | PARTIELLEMENT VALIDÉ (signalisation + loopback un processus ; pas deux appareils) | Reporté |

A5 n’est **pas** déclarée totalement validée. Voir `docs/engines/A6_STATUS.md` … `A9_STATUS.md` et `docs/engines/OMNI_MASTER_ROADMAP.md` (A10–A18 encore obligatoires).

## A5-1 — OCR

- Implémenté : `fra+eng`, images vides/invalides, intégration `presence.see` → cycle.
- Testé techniquement : `tests.test_ocr`.
- Simulé : non.
- Non testé physiquement : OCR depuis caméra téléphone.
- Dépendances : Tesseract 5.4 Apache-2.0, tessdata utilisateur `%LOCALAPPDATA%\omni-tesseract\tessdata`.
- Blocage matériel : PATH Tesseract souvent absent ; fixer `TESSDATA_PREFIX` et PATH avant les tests.
- Logiciel restant : aucun pour la stabilisation actuelle.

## A5-2 — Intelligence visuelle

- Implémenté : image → OCR → `run_sync` → Hortense ; pas de stockage auto des mots OCR ; actions sensibles non autorisées.
- Testé techniquement : `tests.test_visual_reading`, `tests.test_funet_device_camera`.
- Simulé : PNG générés en test.
- Non testé physiquement : photo prise dans FUNET puis analysée.
- Logiciel restant : aucun pour la stabilisation actuelle.

## A5-3 — Objets et visages

- Implémenté : YOLOX-Nano (objets), YuNet (visages), indépendants.
- Testé techniquement : `tests.test_object_detection`.
- Simulé : fixtures locales.
- Non testé physiquement : scène caméra live.
- Logiciel restant : aucun détecteur supplémentaire.

## A5-4 — Lèvres

- Implémenté : `OmniSpeechClock` piloté par `AudioPlayer.onPositionChanged` ; interrupt ; re-arm.
- Testé techniquement : positions injectées (simulations).
- Simulé : oui, accepté pour cette étape.
- Non testé physiquement : position réelle du plugin audioplayers.
- Blocage : harness Flutter sans implémentation native audioplayers.
- Logiciel restant : mesure physique reportée ; pas de second horloge.

## A5-5 — Reconnaissance vocale

- Implémenté : FUNET capture WAV → `device_audio_base64` → Vosk → cycle → Hortense ; repli `device_text_fallback` étiqueté ; micro serveur non ouvert sur ce parcours.
- Testé techniquement : `tests.test_open_stt`, `tests.test_funet_device_mic`.
- Simulé : WAV Hortense injecté (ce n’est pas un micro physique).
- Non testé physiquement : phrase parlée dans le micro FUNET.
- Dépendances : Vosk 0.3.45 + `vosk-model-small-fr-0.22` Apache-2.0.
- Logiciel restant : aucun pour la priorisation Vosk / repli.
- Note stabilisation : `capture_microphone` borne la découverte PortAudio (~2 s) et le budget total (~6,5 s) pour renvoyer une erreur précise au lieu de bloquer.

## A5-6 — Caméra

- Implémenté : capture Windows (avicap32), Web (getUserMedia), aperçu rafraîchi, états, envoi JPEG ; Android/iOS = absent déclaré.
- Testé techniquement : contrat image `test_funet_device_camera` ; `FunetDeviceTurn.watch == false`.
- Simulé : PNG de test côté serveur.
- Non testé physiquement : aperçu dans la fenêtre FUNET, Android, iOS.
- Blocage matériel : pas de téléphone / adb / iOS sur cette machine.
- Logiciel restant : capture native mobile quand les appareils seront disponibles (hors cette mission).

## A5-7 — WebRTC

- Implémenté : mailbox `call_signal` ; STUN documenté ; `media_status` honnête (`webrtc_media` et `two_devices` faux) ; loopback aiortc un processus ; Web `RTCPeerConnection` offre ; Windows/Android/iOS sans peer média.
- Testé techniquement : `tests.test_call_signal`, `tests.test_webrtc_media`, `funet_call_link_test`.
- Simulé : loopback ≠ appel réel.
- Non testé physiquement : deux appareils, TURN, ICE NAT.
- Dépendances : aiortc BSD-3 ; `flutter_webrtc` non ajouté (analyse build Windows).
- Logiciel restant pour plus tard : peer natif compatible, TURN, transport A/V entre appareils — sans prétendre que c’est fait.

## Préservé

AgentOrchestrator (20 agents), 110 profils, cycle cognitif unique, mémoire, Hortense, visage jaune, Vosk, Tesseract, YuNet, YOLOX-Nano, OmniSpeechClock, signalisation WebRTC.
