# Étape 6 — Fusion Intelligence Suite

## Objectif

Assistant intelligent des sessions Fusion — **éphémère par défaut**.
FUNET = UI + A/V ; JARVIS Core = intelligence.

## Modules

| Module | Rôle |
|--------|------|
| `session_intelligence.py` | État session |
| `live_conversation.py` | Aide si sollicité |
| `participant_context.py` | Roster autorisé |
| `session_summary.py` | Résumé (consentement) |
| `live_translation.py` | Seam Étape 10 |
| `smart_collaboration.py` | Aide collaborative à la demande |
| `context_awareness.py` | Contexte utile sans re-demander |
| `suite.py` / `router.py` | Orchestration + API |

## API `/v1/jarvis/fusion/*`

analyze · assist · participants · summary · translate · collaborate · context · feedback

`autoApplied=false` · `ephemeral=true` sauf `consentPersist=true` sur summary.
