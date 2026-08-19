# Étape 2 — Architecture de communication FUNET ↔ JARVIS Core

**Interne.** Objectif : interfaces publiques uniquement, projets indépendants.

## Rôles

| Projet | Rôle |
|--------|------|
| **FUNET** | Application cliente — UI, navigation, publications, Chat/Flow/Fusion/Moi, adaptateurs, **JarvisClient** |
| **JARVIS Core** | Serveur / cerveau / OS — API, IA, raisonnement, commandes, mémoire, skills |

## Flux officiel

```text
FUNET (UI / Voix / Chat)
    → JarvisClient                    [FUNET — interface publique]
        → POST /v1/jarvis/turn        [JARVIS Core — Integration API]
        → POST /v1/jarvis/chat/{id}
        → GET  /v1/jarvis/status
        → GET  /v1/jarvis/contract
        → /v1/jarvis/memory/*         [Memory & Personalization]
    → JarvisActionExecutor            [FUNET — exécute action codes]
        → Navigation / UI FUNET
```

Aliases de compatibilité (même cerveau) :

- `POST /jarvis/core`, `/jarvis/assistant`, `/jarvis/command`
- `POST /chat/{userId}`
- `GET /health`

## Contrat d'enveloppe (turn)

```json
{
  "success": true,
  "action": "OPEN_HOME | CONVERSATION | CLARIFY | …",
  "message": "texte TTS / UI",
  "payload": {},
  "requires_confirmation": false
}
```

FUNET exécute `action` localement. JARVIS Core ne connaît jamais les widgets Flutter.

## Ce qui reste côté FUNET (adaptateurs, pas le cerveau)

| Composant | Rôle Étape 2 |
|-----------|----------------|
| `JarvisClient` | **Seul** client HTTP officiel |
| `JarvisActionExecutor` | Traduit codes → navigation FUNET |
| `FunetHostNavigationBridge` | Implémente le contrat host |
| `ContextEngine` | Snapshot écran pour le serveur |
| Awareness / ConversationHandler / `jarvis_sdk` | **Fallback offline / latence** — pas l'API publique |

`packages/jarvis_sdk` = contrats host + fallback appareil. Le cerveau serveur est **jarvis_core** Python.

## Interdits

- Widgets FUNET → modules internes JARVIS
- Logique IA nouvelle dans FUNET
- Pages Flutter dans jarvis_core
- Dépendance circulaire
- Appels directs aux routers CRUD internes depuis FUNET

## Fichiers clés

| Côté | Fichier |
|------|---------|
| FUNET | `lib/core/jarvis/client/jarvis_client.dart` |
| FUNET | `lib/core/jarvis/jarvis_api_client.dart` (transport) |
| FUNET | `lib/core/jarvis/jarvis_action_executor.dart` |
| Core | `app/public_api/router.py` (`/v1/jarvis/*`) |
| Core | `app/jarvis_core/core_engine.py` |
| Core | `app/hosts/funet/adapter.py` |
