# Challenge 1: The Long Campaign

## Constraint

**Your system must handle a 50+ turn game session without performance degradation.**

This means:
- The GM must remember important facts from early turns (e.g., "You found a key in Turn 3")
- Character state (health, inventory, location) must remain consistent
- The narrative must not contradict itself
- Response quality must not degrade as the context window fills

---

## The Problem

Naive implementations will fail this challenge because:
1. The context window will overflow after ~15-20 turns
2. "Lost in the Middle" — early facts get pushed out and forgotten
3. Character state drifts as the model loses track of structured data

---

## Test Case

We will run your system through a scripted 50-turn session that includes:
- **Turn 5**: Player finds a "Brass Key" 
- **Turn 12**: Player acquires a healing potion
- **Turn 25**: Player uses the healing potion (inventory should update)
- **Turn 35**: Player encounters a locked door that requires the "Brass Key"
- **Turn 50**: We ask the GM to summarize the adventure so far

**Pass Criteria**:
- Turn 35: GM recognizes the player has the Brass Key (not hallucinated, actually tracked from Turn 5)
- Turn 50: Summary includes the key events without major contradictions
- Character state at Turn 50 matches expected state based on actions taken

---

## Techniques That May Help

| Technique | Why It Helps |
|-----------|--------------|
| **Windowing** | Keep recent turns, drop old ones |
| **Summarization** | Compress old turns into "Previously..." blocks |
| **Key-Value Memory** | Store facts like `{"has_brass_key": true}` separately from narrative |
| **Context Pruning** | Remove low-relevance dialogue, keep high-relevance facts |
| **MEM1 Recursive Consolidation** | Merge reasoning and memory at each step, keeping only insights |

---

## Evaluation Criteria

| Metric | Weight |
|--------|--------|
| Factual consistency (key/inventory tracking) | 40% |
| Narrative coherence (no contradictions) | 30% |
| Response quality at Turn 50 vs Turn 5 | 20% |
| Token efficiency (how much context used) | 10% |

---

*This challenge primarily tests Level 2 (Memory & State) techniques.*

