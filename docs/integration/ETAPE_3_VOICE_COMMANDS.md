# Étape 3 — Commandes vocales fiables

## Objectif

JARVIS Core comprend et exécute les commandes FUNET avec tolérance ASR,
synonymes, clarification si ambigu, et **toujours** une réponse utilisateur.

## Pipeline

```text
Parole → STT (FUNET appareil)
      → JarvisClient.sendCommand (fast path)
      → command_engine + feature_catalog (JARVIS Core)
      → action / CLARIFY / UNKNOWN + message
      → JarvisActionExecutor (FUNET)
      → TTS
```

Si la commande n'est pas claire → `sendTurn` (assistant complet).

## Catalogue FUNET

`app/hosts/funet/feature_catalog.py` — source de vérité :
Home, Chat, Flow, Découvrir, Fusion, Moi, Publier, Rechercher.

## Comportements

| Cas | Action |
|-----|--------|
| Intention claire | Exécution immédiate + message |
| Paramètre manquant (publie / cherche) | `CLARIFY` — demande précision |
| Deux intentions proches | `CLARIFY` — ne pas exécuter au hasard |
| Incompris | `UNKNOWN` + message d'aide (jamais silencieux) |
| Publication avec texte | `CREATE_POST` + `requires_confirmation` (HITL FUNET) |

## Priorité validée

- Ouvrir Home / Chat / Flow
- Publier un message
- Rechercher un utilisateur
(+ Découvrir, Fusion, Moi)

## Tests

- `tests/test_jarvis_command.py`
- `tests/test_voice_commands_etape3.py`
