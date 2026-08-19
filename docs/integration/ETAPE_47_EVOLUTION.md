# Étape 47 — Self-Evolving Intelligence & Capability Optimization

**Canon :** `jarvis_core` — `app/evolution_intelligence/`  
Boucle : MESURER → COMPRENDRE → PROPOSER → EXPÉRIMENTER (sandbox) → COMPARER → VALIDER → ROLLBACK.  
**Réutilise** Learning (21), Correction (16), Health (23), Optimize (25), Self-Healing (38), Anticipation (45), Mission (46).  
**Pas** un second Learning / Self-Correction / Health / Performance engine.  
**Jamais** de modification autonome du code de production.

**FUNET :** `JarvisClient.evolution*` uniquement.

## API

`POST /v1/jarvis/evolution/*` — status, baseline, evaluate, diagnose, propose, experiment, compare, promote, rollback, capabilities, apply-safe, feedback, report, assist

Rapport : `ETAPE_47_EVOLUTION_RAPPORT.md` — **VALIDÉE** (pytest + probe `:8023` + Flutter host).
