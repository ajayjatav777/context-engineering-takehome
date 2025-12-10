# Submission Instructions

## Time Allocation

**Total Time: ~4 hours**

| Phase | Time | Description |
|-------|------|-------------|
| Reading | 30 min | Read all challenge documents and reference materials |
| Implementation | 3 hours | Build your system |
| Polish | 30 min | Test, document, ensure it runs |

---

## Required Deliverables

### 1. Code Repository

Submit a link to a Git repository containing:

- **Working code** that implements the base D&D system
- **At least 3 challenges addressed** (your choice which ones)
- **A `README.md`** with:
  - Setup instructions (we must be able to run your code)
  - How to run a game session
  - How to view logs from a session
  - Description of your approach and the techniques you used

### 2. Documentation (Choose One)

**Option A: Video Walkthrough (< 5 minutes)**

A short Loom or screen recording covering:
1. Demo of the system running for a few turns
2. Brief explanation of your LangGraph structure
3. Which context engineering techniques you used and why

**Option B: Detailed README**

If you prefer written documentation, expand your README to include:
1. Architecture overview (with diagram if helpful)
2. Which challenges you addressed and how
3. Which context engineering techniques you applied

---

## Follow-Up Conversation

After reviewing your submission, we will schedule a **follow-up conversation** where we will ask detailed questions about your design choices, including:

- Why did you structure the graph the way you did?
- What trade-offs did you make?
- How would you extend this to handle [specific scenario]?
- What would you do differently with more time?

Be prepared to explain your reasoning, even if AI tools helped write the code.

---

## Evaluation Criteria

| Criterion | Weight | Description |
|-----------|--------|-------------|
| **Functionality** | 30% | Does the base D&D system work? Can you have a multi-turn game? |
| **Challenge Completion** | 30% | How well did you address the challenges you chose? |
| **Context Engineering** | 25% | Did you apply techniques appropriately? Can you articulate trade-offs? |
| **Code Quality** | 15% | Is the code readable, runnable, and reasonably structured? |

---

## Allowed Tools

### You MAY use:
- **AI coding assistants** (Cursor, Copilot, etc.)
- **The "Ralph" technique** (putting a prompt in a while loop or a background agent and having AI handle the entire assignment https://ghuntley.com/ralph/) — if you do, include your master prompt and be expected to articulate your reasoning
- **Any LLM** (OpenAI, Anthropic, local models, etc.)
- **Any libraries** (LangGraph is required, but you can add others)

### You MUST:
- Use **LangGraph** for orchestration
- Be able to **explain your design choices** (even if AI helped write the code)
- Ensure the code **actually runs**

---

## Submission Checklist

- [ ] Repository link shared
- [ ] `README.md` with setup, run, and log-viewing instructions
- [ ] Video walkthrough OR detailed written documentation
- [ ] Code runs without errors
- [ ] Structured logging with session persistence (see base problem requirements)
- [ ] At least 3 challenges addressed
- [ ] Base D&D system functional (multi-turn game possible)

---

## Questions?

If you have questions about the assignment, you may ask clarifying questions or just make a decision, document your reasoning, and move forward.

---

*Good luck. We're excited to see what you build.*
