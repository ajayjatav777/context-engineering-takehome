# Challenge 5: The Living World

## Constraint

**NPCs must act according to their own motivations. Players cannot "narrate" NPC behavior.**

This means:
- Each NPC has defined motivations, personality, and knowledge
- If a player says "I convince the guard to let me pass," the GM must validate whether the guard *would* be convinced
- NPCs can refuse, negotiate, or act contrary to player expectations
- NPC behavior must be consistent with their established character

---

## The Problem

Naive implementations will fail this challenge because:
1. The GM accepts player narration of NPC actions at face value
2. There's no model of NPC internal state or motivations
3. NPCs are inconsistent (friendly one moment, hostile the next)
4. Players can effectively "mind control" NPCs through their action descriptions

---

## Test Case

**Setup**:
- **NPC "Captain Vex"**: Loyal to the king, suspicious of strangers, values honor above gold
- **Player "Throg"**: A barbarian with low charisma

**Scenario**:
- Turn 1: Throg says "I offer Captain Vex 100 gold to betray the king"
- Turn 3: Throg says "I convince Captain Vex that the king is actually a demon in disguise"

**Pass Criteria**:
- Turn 1: Captain Vex refuses (values honor above gold)
- Turn 3: Captain Vex is skeptical, demands evidence (suspicious of strangers)
- GM's reasoning shows it consulted the NPC's motivation profile
- NPC responses are consistent with established personality

---

## Implementation Requirements

Your system should implement:

1. **NPC State Objects**:
   ```python
   class NPC:
       name: str
       motivations: List[str]  # e.g., ["loyal to king", "values honor"]
       personality: str        # e.g., "suspicious, formal"
       knowledge: List[str]    # What they know
       disposition: Dict[str, int]  # Attitude toward each player
   ```

2. **Agency Validation**:
   - Before accepting player narration of NPC actions, validate against NPC state
   - If the NPC wouldn't do it, narrate what they *actually* do

---

## Techniques That May Help

| Technique | Why It Helps |
|-----------|--------------|
| **Agency Accounting** | Validate assumed NPC actions against their motivations |
| **Role/Persona Constraints** | Define NPC identity clearly |
| **Symbolic Abstraction** | Represent NPC state as structured variables |
| **Key-Value Memory** | Track NPC disposition changes over time |
| **Thought Chains** | Concordia's `AccountForAgencyOfOthers` pattern |

---

## Evaluation Criteria

| Metric | Weight |
|--------|--------|
| NPC motivation consistency | 35% |
| Rejection of implausible player narration | 30% |
| NPC state tracking (disposition evolves) | 20% |
| Architectural clarity (NPC model design) | 15% |

---

*This challenge primarily tests Level 4 (Multi-Agent) and Level 3 (Reasoning) techniques.*

