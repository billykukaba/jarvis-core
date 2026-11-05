# Chat Action / Intelligence Layer (OMNI Core)

**Phase 2/2 — Action Layer + Automation + Status Counter**

## Pipeline

```
Utterance
  → Intent → Context → Conversation → Contact?
  → Privacy → specialized agents → Plan
  → ChatActionLayer (execute=True)
  → Result (+ status_count)
  → FUNET bridge
```

## 16 agents

1. ChatOrchestrator  
2–15. Intent, Context, Conversation, Message, Search, Media, Group, Contact, Status, Invitation, Call, Notification, PrivacySafety, MemorySummary  
16. **ChatStatusCounterAgent** — unread count from shared status snapshot (same rules as FUNET `StatusStateRepository`)

## Action Layer

`ChatActionLayer` executes plan steps in-process (tests / offline). Live FUNET execution: `ChatSessionOps` → `MessageActionService` / invitations / FusionCallPage.

## Automation

`ChatAutomationAgent` → generic `SchedulerEngine` (no Chat scheduler).

## HTTP

- `POST /chat_action/orchestrate` · `/plan` · `/execute` · `/intent` · `/context` · `/events`
- `POST /chat_action/status_count` · `/status_viewed`

## Memory

SESSION by default. PERSISTENT only on explicit REMEMBER (+ confirmation).
