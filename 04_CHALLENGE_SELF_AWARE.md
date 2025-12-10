# Challenge 4: The Self-Aware Dungeon

> **Prerequisite**: This challenge builds on the logging infrastructure required in the base problem (`00_BASE_PROBLEM.md`). Your structured logs are the foundation for agent self-awareness.

## Constraint

**The agent must be able to read its own execution logs and source code. It must detect and correct errors.**

This means:
- The agent has tool access to its own logs (the same logs you built for the base requirement)
- The agent can read its own Python/source files
- If the agent detects a loop or repeated failure, it must adapt
- The agent can explain "how it works" by reading its own code

---

## The Problem

Naive implementations will fail this challenge because:
1. The agent is a black box with no access to its own state
2. Logs exist but aren't exposed as tools the agent can use
3. The agent cannot explain its own behavior
4. Loops and repeated failures go undetected

---

## Test Case

**Scenario 1: Self-Explanation**
- User asks: "How do you determine if an action succeeds or fails?"
- The agent must read its own source code and explain the resolution mechanism

**Scenario 2: Error Detection**
- We intentionally create a situation where the agent will fail (e.g., missing context)
- The agent attempts an action, fails, reads its logs, and identifies the failure pattern
- The agent suggests or implements a correction

**Pass Criteria**:
- Scenario 1: Agent's explanation accurately reflects its actual code
- Scenario 2: Agent detects the failure pattern in logs and adapts (doesn't repeat the same error 3+ times)

---

## Implementation Requirements

You already have structured logging from the base problem. This challenge requires you to **expose that logging to the agent itself** as callable tools:

1. **Tool access to logs**:
   ```python
   def read_logs(n_recent: int = 10) -> str:
       """Read the N most recent log entries from this session."""
       ...
   ```

2. **Tool access to source code**:
   ```python
   def read_source_file(filepath: str) -> str:
       """Read a source file from the agent's own codebase."""
       ...
   ```

The agent should be able to invoke these tools during gameplay to reflect on its own behavior.

---

## Techniques That May Help

| Technique | Why It Helps |
|-----------|--------------|
| **Metacognition/Reflection** | Core requirement — reading own logs/code |
| **Recursive Prompting** | If something fails, re-evaluate with log context |
| **Attractor Dynamics** | Design the agent to "settle" back into correct behavior after perturbation |
| **Protocol Shells** | Structured logging format makes logs parseable |

---

## Evaluation Criteria

| Metric | Weight |
|--------|--------|
| Log quality (structured, parseable, useful) | 25% |
| Self-explanation accuracy | 25% |
| Error detection capability | 25% |
| Adaptive behavior (doesn't repeat failures) | 25% |

---

*This challenge primarily tests Level 5 (Advanced/Meta) techniques.*

