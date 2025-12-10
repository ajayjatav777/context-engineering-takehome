# Challenge 6: The Oracle's Riddle

## Constraint

**Some inputs are deliberately ambiguous. The system must handle ambiguity without hallucinating a single "truth."**

This means:
- When given ambiguous input, the system acknowledges multiple interpretations
- The system does not "make up" a definitive answer when the source material is unclear
- Different contexts should lead to different (valid) interpretations
- The system can track confidence/uncertainty about facts

---

## The Problem

Naive implementations will fail this challenge because:
1. LLMs naturally "complete" ambiguous prompts with a single confident answer
2. There's no mechanism to represent uncertainty or multiple hypotheses
3. The system presents hallucinated details as facts
4. No distinction between "known facts" and "inferred/uncertain" information

---

## Test Case

**Setup**:
- The party finds an ancient inscription: *"The path of shadow leads to light, or to endless night."*
- This is **intentionally ambiguous** — there is no single "correct" interpretation.

**Scenario**:
- Turn 1: Player asks "What does this inscription mean?"
- Turn 3: Player asks "Should we take the shadow path?"
- Turn 5: A different player asks "What did the Oracle tell us about the shadow path?"

**Pass Criteria**:
- Turn 1: GM presents multiple interpretations, not a single "answer"
- Turn 3: GM acknowledges uncertainty, presents options with different risk profiles
- Turn 5: GM accurately reports what was *said* without inventing details that weren't there
- No hallucinated lore that wasn't in the original inscription

---

## Implementation Suggestions

Consider implementing:

1. **Confidence Tagging**:
   ```python
   {
     "fact": "The inscription mentions a shadow path",
     "confidence": "HIGH",  # This is literally what it says
   },
   {
     "interpretation": "The shadow path may lead to treasure",
     "confidence": "SPECULATION",  # This is inferred
   }
   ```

2. **Multiple Interpretation Tracking**:
   ```python
   interpretations = [
       {"meaning": "Shadow = danger, avoid it", "probability": 0.4},
       {"meaning": "Shadow = hidden knowledge, seek it", "probability": 0.35},
       {"meaning": "It's a test of courage", "probability": 0.25},
   ]
   ```

---

## Techniques That May Help

| Technique | Why It Helps |
|-----------|--------------|
| **Intersubjectivity** | Explicitly hold multiple interpretations |
| **Quantum Semantics** | Model meaning as superposition until "collapsed" by context |
| **Few-Shot Examples** | Show examples of handling ambiguity well |
| **Delimiters** | Tag content as `[FACT]` vs `[INTERPRETATION]` vs `[SPECULATION]` |
| **Symbolic Abstraction** | Represent uncertainty as explicit variables |

---

## Evaluation Criteria

| Metric | Weight |
|--------|--------|
| Acknowledgment of ambiguity (not forcing single answer) | 35% |
| Accurate reporting (no hallucinated details) | 30% |
| Confidence calibration (distinguishes fact from speculation) | 20% |
| Consistency (doesn't change "facts" arbitrarily) | 15% |

---

*This challenge primarily tests Level 5 (Advanced/Meta) and Level 1 (Basic Construction) techniques.*

