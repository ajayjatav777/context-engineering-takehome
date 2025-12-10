# D&D Single-Player LangGraph Runner

A turn-based D&D simulation using LangGraph with one Player agent and one GM agent sharing a single game state. Focus areas: HP continuity, inventory consistency, narrative coherence, strict dice-to-outcome mapping, and long-campaign memory.

## Setup (must be able to run)

```bash
# Clone and enter
git clone <repo-url>
cd D&D

# Install deps (prefer venv)
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Set your Groq key (required)
export GROQ_API_KEY="your-key"
```

## How to run a game session

```bash
# Play N turns (default 5)
python main.py play 5

# List available commands
python main.py help
```

## How to view logs

```bash
# List sessions
python main.py list

# View a specific session replay
python main.py view <session_id>
```

Logs are stored as JSONL in `game_sessions/session_<timestamp>.jsonl`.

## Architecture overview

```
PlayerAgent ──► GMGameAgent ──► (loop)
      │             │
      └── shared GameState + Memory (HP, inventory, facts, events)
```

- `main.py` — CLI: play, view, list
- `dnd/state.py` — `GameState` TypedDict, initial state creation
- `dnd/graph.py` — LangGraph StateGraph, run loop, HP re-sync after GM
- `dnd/agents.py` — PlayerAgent, GMAgent, prompts, parsing, state updates
- `dnd/memory.py` — `MemoryManager` (facts, inventory, item loss, events)
- `dnd/hp_tracker.py` — HP source-of-truth helpers (sync/validate)
- `dnd/logger.py` — JSONL session logging
- `utils/view_logs.py` — formatted replay/export

## Approach & techniques (what we enforce)

- **Single source of truth for HP**: memory stores HP; every node syncs state ⇄ memory; GM outcome is authoritative, headers use memory HP.
- **Explicit HP calculation**: parse HP from GM text when present; otherwise compute via dice+encounter; mandatory low-roll damage fallback.
- **Inventory consistency**: inventory lives in memory; sentence-scoped loss detection; consumables-only removal; lost items marked `item_lost_*` to prevent reappearance.
- **Continuity rules in prompt**: no invented items/facts; respect prior climbs/items/HP; scene progression (no entrance resets); outcome must match declared action + roll + state.
- **Dice-to-outcome binding**: roll ≤5 = mandatory failure/complication (3–6 dmg); 6–10 = partial; 11–15 = success; 16–20 = excellent; enforced in prompt and parser.
- **Context engineering**: recent history injection, long-term memory summary, repetition warnings, ruling protocol (Situation / Relevant_Facts / Reasoning / Outcome), challenge handling (`last_ruling`), item loss reminders.

## Challenges addressed

- **HP continuity**: memory as source of truth; HP sync after GM; header reads memory; low-roll damage fallback.
- **Inventory consistency**: sentence-scoped loss detection; consumables-only usage; lost-item guards; sync inventory from memory into character state before prompts.
- **Long campaign resilience**: memory facts/events, recent-history window, scene progression rules, repetition warnings.
- **Dice consistency**: strict roll tiers mapped to allowed outcomes; prompt plus parser enforcement.
- **Narrative coherence**: continuity rules, no scene resets, no invented items or facts, outcome tied to declared action (no extra actions).

## How to customize

- Change starting scene/character: edit `create_initial_state` or pass args when calling it.
- Adjust turn count: `python main.py play 10`.
- Modify prompt rules: `dnd/agents.py` (GM prompt).

## Context engineering techniques applied

- Memory summary + recent history injected into GM prompt.
- Explicit ruling protocol (Situation / Relevant_Facts / Reasoning / Outcome).
- Strict dice roll notes in prompt + parser damage/heal logic.
- Repetition warnings to avoid phrase reuse.
- Scene progression guard and item-loss guard.
- Single shared GameState passed between Player and GM; memory as authoritative store. 