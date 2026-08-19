# Étape 7 — Social Intelligence Suite

**Statut :** implémenté  
**Intelligence :** JARVIS Core uniquement  
**FUNET :** client (événements publics + affichage)

## API

| Méthode | Chemin |
|---------|--------|
| POST | `/v1/jarvis/social/context` |
| POST | `/v1/jarvis/social/recommend` |
| POST | `/v1/jarvis/social/trends` |
| POST | `/v1/jarvis/social/community` |
| POST | `/v1/jarvis/social/discover` |
| POST | `/v1/jarvis/social/notifications/assist` |
| POST | `/v1/jarvis/social/assist` |
| POST | `/v1/jarvis/social/feedback` |

## Modules Core

`app/social_intelligence/` — Context, Recommendation, Trend, Community,
Smart Discovery, Notification Intelligence, Social Assistant, Suite, Router.

## Confidentialité

- Signaux publics / autorisés uniquement
- Refus des sondages privés (DM, mot de passe, etc.)
- Notifications : type/compteur seulement (pas de corps)
- Isolation préférences par `userId`
- Persistance feedback uniquement avec `consentPersonalize`
- `autoApplied` toujours `false`

## FUNET

- Client : `socialRecommend` / `trends` / `discover` / `assist` / `notifications`
- Digest Home : `CoreSocialDigestProvider` → Core recommend
