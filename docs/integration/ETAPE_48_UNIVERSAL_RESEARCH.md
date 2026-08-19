# Étape 48 — Universal Knowledge & Research Intelligence

**Canon :** `jarvis_core` — `app/universal_research_intelligence/`  
Pipeline : QUESTION → DECOMPOSE → PLAN → SEARCH → VERIFY → COMPARE → SYNTHESIZE → ANSWER / UNKNOWN.  
**Réutilise** Knowledge Synthesis (43), Research (35), KG (44), Semantic, Decision, Correction, Learning, Optimize, Evolution.  
**Pas** un second Knowledge / Research / KG / Memory / Reasoning / Learning.  
Jamais inventer sources / résultats / confiance · « je ne sais pas » si insuffisant.

**FUNET :** `JarvisClient.universalResearch*` uniquement.

## API

`POST /v1/jarvis/universal-research/*` — status, decompose, plan, research, verify, compare, synthesize, evidence, redteam, ingest-private, get-private, feedback, assist

Rapport : `ETAPE_48_UNIVERSAL_RESEARCH_RAPPORT.md` — **VALIDÉE** (pytest + probe `:8024` + Flutter host).
