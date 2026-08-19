# Étape 16 — Self Correction Engine

**Port live :** `127.0.0.1:8013`

## Anti-doublon

Extension du package existant `app/self_correction_engine/` :

- CRUD stub conservé (`SelfCorrectionEngine` + router legacy)
- Intelligence : `correction_core.SelfCorrectionCore` (un seul cerveau)
- Échecs host : `AdvancedActionEngine.report_result` → `handle_host_failure`

Pas de second moteur de correction parallèle.

## Capacités

1. **Detect** — ambiguïté, échec action, mismatch, correction utilisateur
2. **Verify before/after** — params, confiance, résultat attendu vs réel
3. **Recover** — message clair + suggestions (jamais silencieux)
4. **Feedback learning** — aliases via Memory (`intent.alias.*`, consent)
5. **Diagnose** — modules + erreurs récentes (advisory, pas de rewrite sécurité)

## API publiques

- `POST /v1/jarvis/correction/detect`
- `POST /v1/jarvis/correction/verify-before`
- `POST /v1/jarvis/correction/verify-after`
- `POST /v1/jarvis/correction/recover`
- `POST /v1/jarvis/correction/feedback`
- `POST /v1/jarvis/correction/diagnose`
- `POST /v1/jarvis/correction/assist`

## Contrôle utilisateur

`autoApplied=false` — pas de modification autonome des permissions / sécurité / données critiques.
