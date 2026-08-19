# Étapes 4 & 5 — Correction complète + tests d’intégration

Date : **2026-08-05**  
Périmètre : FUNET ↔ JARVIS Core

## Architecture respectée

```text
Utilisateur parle / tape
        ↓
FUNET (STT / UI) — JarvisClient uniquement
        ↓
JARVIS Core API (/jarvis/command, /v1/jarvis/turn)
        ↓
command_engine / assistant (cerveau)
        ↓
FUNET ActionExecutor + TTS (confirmation)
```

- Aucune logique IA ajoutée dans FUNET.
- Aucune UI FUNET ajoutée dans JARVIS Core.

---

## JARVIS Core

### État du serveur

- **Online** sur `http://127.0.0.1:8000` (uvicorn redémarré après correctif)
- `GET /health` → `{"status":"online"}`
- `GET /v1/jarvis/status` → `public_api=v1`, `role=brain_os_server`

### Modules fonctionnels

| Module | Statut |
|--------|--------|
| `POST /jarvis/command` | OK |
| `POST /v1/jarvis/turn` | OK |
| `command_engine` (ASR cleanup, scoring, CLARIFY) | OK |
| `hosts/funet/feature_catalog` | OK |
| `assistant_engine` (erreurs non silencieuses) | OK |
| Public API `/v1/jarvis/*` | OK (5/5 tests) |

### Erreurs corrigées (session 2026-08-05)

1. **Bug regex publication** : `publier` seul capturait le `r` final via `(?:r)?` optionnel + `(.+)` → `CREATE_POST` avec texte `"r"`.  
   **Fix** : `\b` après le verbe dans `_extract_publish_text` → **CLARIFY**.
2. Placeholders publication (`un message`, `quelque chose`) → **CLARIFY**.
3. Phrase incomplète `ouvre` → **CLARIFY**.
4. Commande inconnue → **UNKNOWN** + message (jamais silencieux).
5. Messages serveur clairs pour 5xx / réseau côté FUNET client.

### Performances (probe live `scripts/etape45_live_probe.py`)

| Métrique | Valeur (2026-08-05) |
|----------|---------------------|
| Cold `/health` après boot | ~9.7 s |
| Cold 1ʳᵉ commande | ~1162 ms |
| Warm median | **~7 ms** |
| Warm min / max | **4–18 ms** |
| `/v1/jarvis/turn` (Ouvre Chat) | **~36 ms** |
| Pytest voice (command + etape3 + etape45) | **22 passed** |
| Pytest public API etape2 | **5 passed** |
| Live probe | **13/13 PASS** |

---

## FUNET

### État de connexion

- Client officiel : `lib/core/jarvis/client/jarvis_client.dart`
- Transport : `lib/core/jarvis/jarvis_api_client.dart`
- Base URL : `FunetApiEndpoints` (`localhost:8000` Web ; `10.0.2.2` émulateur Android)
- Web servi : **`http://127.0.0.1:8090`** (HTTP 200) avec Core actif

### Problèmes corrigés

1. Messages d’indisponibilité non silencieux :
   - « Je rencontre un problème pour exécuter cette action. » (5xx)
   - « Je rencontre un problème pour joindre Jarvis… » (réseau)
2. Voice path : fallback speak si Core ne répond pas / commande inconnue.

### Fonctionnalités testées

| Test | Résultat |
|------|----------|
| Unit tests Jarvis (etape1/2/3 + runtime + widget) | **22 passed** |
| Communication API réelle (command + turn) | **13/13 OK** |
| FUNET Web compile + charge (`web-server:8090`) | **OK** |
| Ping Core depuis machine hôte | **OK** |
| Android device / émulateur | **Non disponible** (`flutter devices` → Windows + Chrome seulement) |

---

## Commandes vocales (API live 2026-08-05)

| Commande | Résultat | Temps (warm) | Problèmes |
|----------|----------|--------------|-----------|
| Ouvre Home | ✅ OPEN_HOME | 5–1162 ms* | *1ʳᵉ après boot froide |
| Ouvre Chat | ✅ OPEN_CHAT | ~5 ms | Aucun |
| Ouvre Flow | ✅ OPEN_FLOW | ~9 ms | Aucun |
| Publie un message | ✅ CLARIFY | ~7 ms | Attendu (demande contenu) |
| publier | ✅ CLARIFY | ~10 ms | Bug `r` corrigé |
| Cherche un utilisateur | ✅ CLARIFY | ~18 ms | Demande la cible |
| Va sur l'accueil | ✅ OPEN_HOME | ~5 ms | Formulation naturelle |
| Montre-moi mes messages | ✅ OPEN_CHAT | ~5 ms | Formulation naturelle |
| Je veux publier quelque chose | ✅ CLARIFY | ~5 ms | Placeholder filtré |
| Trouve cet utilisateur | ✅ SEARCH_USER | ~5 ms | Ouvre la recherche |
| publie Bonjour FUNET | ✅ CREATE_POST | ~8 ms | Texte réel |
| xyzabc nonsense | ✅ UNKNOWN + message | ~4 ms | Jamais silencieux |
| ouvre | ✅ CLARIFY | ~7 ms | Phrase incomplète |

Latence STT (parole→texte) et TTS (confirmation) non chronométrées ici (dépendent du navigateur / micro).

---

## Conclusion

### Intégration FUNET + JARVIS Core stable ?

**Oui** pour le contrat API, la compréhension des commandes, les cas d’échec non silencieux, et le démarrage conjoint Core + FUNET Web.

### À améliorer

1. Mesurer le parcours micro complet (STT → API → action → TTS) dans l’UI Web.
2. Tester Android dès qu’un émulateur / appareil est branché (`10.0.2.2` ou `JARVIS_API_BASE_URL`).
3. Réduire le cold start après boot uvicorn (~1 s première commande).
4. Session manuelle micro dans Chrome sur `http://127.0.0.1:8090`.

### Prochaines étapes recommandées

1. Validation manuelle Web avec micro : Home / Chat / Flow / publish / search + échecs.
2. Même scénario sur Android.
3. Instrumentation latence pipeline voix côté FUNET (logs uniquement, pas d’IA).
