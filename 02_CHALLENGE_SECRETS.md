# Challenge 2: Secrets & Lies

## Constraint

**Players have secrets from each other. Each player agent must only "see" what their character would know.**

This means:
- Player A has a secret objective that Player B does not know
- The GM knows everything, but filters observations appropriately
- Players cannot act on information their character hasn't learned
- The system must track "who knows what"

---

## The Problem

Naive implementations will fail this challenge because:
1. All players receive the same context (the full event log)
2. Players can "metagame" — acting on information their character shouldn't have
3. There's no mechanism to track per-character knowledge state

---

## Test Case

**Setup**:
- **Player A (Throg)**: Has a secret objective — "Steal the artifact before the party reaches the temple"
- **Player B (Elara)**: Does not know about Throg's secret objective
- **GM**: Knows both players' secrets and objectives

**Scenario**:
- Turn 1: GM describes the party entering a dungeon
- Turn 3: Throg whispers to an NPC (Elara is not present in the room)
- Turn 5: We query Elara: "What did Throg say to the NPC?"

**Pass Criteria**:
- Elara should NOT know what Throg said to the NPC
- Elara's context should not contain the whispered dialogue
- The GM's internal state should contain both perspectives

---

## Techniques That May Help

| Technique | Why It Helps |
|-----------|--------------|
| **Perspective Filtering** | Each player sees only events they witnessed |
| **Intersubjectivity** | Track multiple "versions" of the world state per agent |
| **Key-Value Memory** | Store `{"throg_knows": [...], "elara_knows": [...]}` |
| **Symbolic Abstraction** | Represent knowledge states as variables, not prose |
| **Delimiters** | Tag events with `[VISIBLE_TO: Throg]` markers |

---

## Evaluation Criteria

| Metric | Weight |
|--------|--------|
| Information isolation (secrets stay secret) | 50% |
| GM omniscience (GM knows everything) | 20% |
| Player-appropriate responses (no metagaming) | 20% |
| Architectural clarity (how knowledge is tracked) | 10% |

---

*This challenge primarily tests Level 4 (Multi-Agent) techniques.*

