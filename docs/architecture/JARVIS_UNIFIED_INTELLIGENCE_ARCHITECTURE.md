# JARVIS Unified Intelligence Architecture

**Interne — Confidentiel**

Complète Tomes 6–8 et la Phase C.  
Principe : **une seule intelligence**, plusieurs **capacités** techniques séparées.

---

## Principe

| Séparé techniquement | Unifié pour l’utilisateur |
|----------------------|---------------------------|
| Modules, tests, sécurité, perf | Une identité JARVIS, une voix, une décision |

Les capacités **ne répondent jamais** directement à l’utilisateur.  
Seul le **Intelligence Core** (façade `JarvisUnifiedIntelligence` → `IntelligenceLayer`) formule la réponse.

---

## Architecture cible

```text
Utilisateur
    ↓
JARVIS Interface (Voix / Texte / Actions FUNET)
    ↓
JarvisUnifiedIntelligence   ← point d’entrée unique recommandé
    ↓
Intelligence Layer          ← Unified Context & Reasoning
  (Intention → Cognition → Plan → Decision → Response)
    + Trust & Safety
    + Memory / Context partagés (permissions)
    ↓
Capability Orchestrator     ← AgentOrchestrator (interne, pas un 2e assistant)
    ↓
Capacités : Memory · Voice · Creator · Fusion · Social · Vision
            · Translation* · Safety · Learning* · Goal*
    ↓
Action Engine → FUNET
```

\* Préparé (Tomes 6/8) — pas d’implémentation inventée hors mission.

### Anti-doublon

| Rôle unifié | Implémentation existante | Ne pas créer |
|-------------|--------------------------|--------------|
| Intelligence Core | `IntelligenceLayer` + `JarvisUnifiedIntelligence` | Second « cerveau » parallèle |
| Capability router | `AgentOrchestrator` | Second orchestrator métier |
| Mémoire globale | `MemoryManager` + `ContextManager` | Mémoire privée par agent |
| Voix produit UI | `lib/core/voice/*` | Fusion forcée avec fondation |

---

## Capacités ↔ code

| Capacité | Code | État |
|----------|------|------|
| Memory | `memory/` + `security/memory_permission.dart` | Actif |
| Voice | `voice/` + `conversation/` | Actif (fondation) |
| Creator | `agents/creator/` | Actif |
| Fusion | `agents/fusion/` | Actif |
| Social | `agents/social/` | Actif |
| Vision | `agents/vision/` | Actif |
| Safety | `security/` + Knowledge | Actif |
| Translation / Goal / Learning / AI Rep | préparés | Hors code |

---

## Règles de communication

1. UI / Voice → **UnifiedIntelligence** (ou IntelligenceLayer).  
2. Capacités reçoivent `AgentRequest` avec **même** Context + Memory.  
3. Capacités renvoient des **faits / suggestions** (`AgentResult`) — pas une identité.  
4. `ResponseStrategy.toJarvisVoice` retire les noms de modules (« Creator Engine », …).  
5. Actions critiques : Decision → Trust → HITL → Action Engine.

---

## Règle permanente

Nouvelle feature = **nouvelle capacité** (ou enrichissement) → intégration au Core → tests → validation → suivante.

Voir Phase C : `PHASE_C_CONSTRUCTION_JARVIS_V1.md`.
