# Rapport — Étape 2 Memory & Personalization Engine

**Date :** 2026-08-06  
**Propriétaire mémoire :** JARVIS Core uniquement

## Conclusion

**Étape 2 terminée et stable** pour la fondation mémoire (STM / LTM / Context + API + branchement tour).  
FUNET reste un client HTTP sans logique de personnalisation locale.

## JARVIS Core

### Modules
| Élément | Statut |
|---------|--------|
| `app/memory_personalization/engine.py` | Réutilisé + branché sur le tour |
| `app/memory_personalization/router.py` | Monté sous `/v1/jarvis` |
| `assistant_engine` | Record turn, référentiels STM, Q&A mémoire, personalize |
| `engine_registry.memory_personalization_engine` | Singleton enregistré |
| CRUD `memory` / `long_term_memory` / `jarvis_unified_memory` | Non utilisés comme cerveau mémoire (inchangés) |

### Architecture
Short-term · Long-term · Context Memory — isolation `user_id` — wipe = droit à l’oubli — personalize sans latence sur OPEN_*.

### Tests réussis
- `pytest` memory + core + public API + knowledge : **23 passed**
- TestClient scénario Ouvre Chat → Retourne là où j’étais → **OPEN_HOME**
- **Serveur uvicorn live** `127.0.0.1:8000` : health + turn + preferences **OK**

### Erreurs corrigées
- Router mémoire non monté / engine non enregistré → **corrigé**
- Tour sans mémoire → **branché**
- `/v1/jarvis/chat` et `/jarvis/core` reçoivent aussi la mémoire

## FUNET

### Modifications
- `JarvisClient` / `JarvisApiClient` : `reportMemoryEvent`, `fetchMemoryContext`, `wipeMemory`
- Test `test/jarvis/memory_client_etape2_test.dart` — **passed**
- Aucune logique d’habitudes / préférences côté Flutter

### Communication
Validée via API publique + client unit tests. Devices : Chrome (web) + Windows ; **pas d’émulateur Android** connecté dans cette session.

## Memory Engine — validation

| Capacité | Validé |
|----------|--------|
| Mémoire courte (retour précédent / dernier) | Oui |
| Préférences CRUD + wipe | Oui |
| Q&A (page plus utilisée, dernière action, rappel) | Oui |
| Isolation multi-utilisateur | Oui |
| Personnalisation conversation (topics) | Oui |
| Pas de verbosité sur navigation vocale | Oui |

## Points avant Étape 3

- Persistance disque durable (aujourd’hui in-memory process) si besoin production
- Brancher `reportMemoryEvent` depuis navigation FUNET (UI) de façon systématique
- Smoke UI Web manuel Chrome + Android device quand un appareil mobile est disponible
- Ne pas démarrer Étape 3 Voice avancée tant que la persistance n’est pas tranchée (optionnel)

## Critères

- JARVIS a une mémoire fonctionnelle : **oui**
- Personnalise ses réponses : **oui** (léger)
- Ne ralentit pas OPEN_* : **oui**
- Séparation FUNET / Core : **oui**
- Serveur lancé et vérifié : **oui**
- Tests Web client + Core : **oui** ; UI Web complète / Mobile device : **partiel** (pas d’émulateur)
