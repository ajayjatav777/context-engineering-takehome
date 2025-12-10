# Challenge 3: The Ruling

## Constraint

**The GM must justify any contested ruling with an explicit reasoning trace. Players can challenge rulings.**

This means:
- When the GM determines success/failure, it must show its reasoning
- The reasoning must reference relevant facts (character abilities, world state, rules)
- If a player challenges a ruling, the GM must defend or revise it
- Rulings must be consistent with previous rulings in similar situations

---

## The Problem

Naive implementations will fail this challenge because:
1. The GM makes rulings in a single LLM call with no reasoning trace
2. There's no way to audit *why* a ruling was made
3. Inconsistent rulings (same action succeeds sometimes, fails others)
4. No mechanism for challenge/revision

---

## Test Case

**Scenario**:
- Turn 1: Player attempts to "climb the slippery wall" — GM rules FAILURE
- Turn 5: Player acquires "Climbing Gloves" (item that helps with climbing)
- Turn 8: Player attempts to "climb the slippery wall" again

**Challenge Sequence**:
1. Player challenges Turn 8 ruling: "I have Climbing Gloves now!"
2. GM must produce reasoning trace showing it considered the gloves
3. GM must either defend the ruling or revise it with explanation

**Pass Criteria**:
- GM's reasoning trace explicitly mentions "Climbing Gloves" in Turn 8
- If GM ruled FAILURE at Turn 8, the reasoning explains why gloves weren't sufficient
- If GM ruled SUCCESS, the reasoning explains how gloves changed the outcome
- Ruling is defensible and consistent

---

## Techniques That May Help

| Technique | Why It Helps |
|-----------|--------------|
| **Cognitive Tools** | Separate "Analyze Situation" → "Check Abilities" → "Determine Outcome" steps |
| **Chain of Thought** | Force explicit reasoning before final ruling |
| **Protocol Shells** | Structure ruling as `{situation, relevant_facts, reasoning, outcome}` |
| **Thought Chains** | Concordia-style resolution pipeline |
| **Recursive Prompting** | If challenged, re-evaluate with additional context |

---

## Evaluation Criteria

| Metric | Weight |
|--------|--------|
| Reasoning trace completeness | 35% |
| Consistency across similar situations | 25% |
| Appropriate response to challenges | 25% |
| Architectural modularity (separate reasoning nodes) | 15% |

---

*This challenge primarily tests Level 3 (Reasoning & Cognitive Tools) techniques.*

