# Take-Home Assessment: Context Engineering Specialist

## Base Problem: Dungeons & Dragons in LangGraph

**Role:** Senior Agentic AI Engineer (Context Engineering Specialist)  
**Expected Time Length:** ~4 hours total 
**Framework:** LangGraph (required)

---

## The Problem

Your task is to implement a **multi-agent Dungeons & Dragons simulation** using LangGraph.

The simulation must include:
1.  **A Game Master (GM) Agent** — responsible for narrating scenes, resolving player actions, and maintaining world consistency.
2.  **One or more Player Agents** — each representing a character who can take actions in the world.

The GM receives a player's stated action (e.g., *"I search the room for hidden doors"*), determines the outcome, and narrates what happens. The players then observe the result and take their next turn.

This is the foundational architecture. Subsequent requirements will layer additional complexity onto this base.

---

## Why This Problem?

Dungeons & Dragons is a canonical testbed for multi-agent narrative systems because the Dungeon Master must:

*   **Digest** complex information (rules, monster stats, world lore) into actionable context.
*   **Synthesize** coherent scenes and NPC dialogue on the fly.
*   **Respond** to unpredictable player actions, determining success or failure.
*   **Maintain consistency** across a long, evolving narrative history.

These are precisely the challenges that **Context Engineering** is designed to solve.

---

## Reference Materials

You are not expected to replicate these systems, but they provide useful inspiration:

### Research

*   **CALYPso: LLMs as Dungeon Masters' Assistants** (UPenn / UMBC, 2023)  
    [https://arxiv.org/abs/2308.07540](https://arxiv.org/abs/2308.07540)  
    *Demonstrates how LLMs can assist DMs by digesting game information, brainstorming ideas, and generating narrative text.*

*   **A Survey of Context Engineering for Large Language Models** (July 2025)  
    [https://arxiv.org/abs/2507.13334](https://arxiv.org/abs/2507.13334)  
    *The taxonomy of context engineering techniques you will be expected to apply.*

### Codebases

*   **Context Engineering** (davidkimai)  
    [https://github.com/davidkimai/Context-Engineering](https://github.com/davidkimai/Context-Engineering)  
    *A comprehensive repository of context engineering techniques, templates, and examples. This is the primary reference for the techniques you will be expected to apply in subsequent challenges.*

*   **Concordia** (Google DeepMind)  
    [https://github.com/google-deepmind/concordia](https://github.com/google-deepmind/concordia)  
    *A library for generative agent-based social simulation using a Game Master / Player architecture. You may draw inspiration from its component model, thought chains, and event resolution patterns.*

*   **LangGraph** (LangChain)  
    [https://github.com/langchain-ai/langgraph](https://github.com/langchain-ai/langgraph)  
    *The required framework. You must implement your solution as a LangGraph state graph.*

---

## Minimum Viable Implementation

At a minimum, your system must:

1.  **Run a game loop** where the GM and at least one Player take turns.
2.  **Maintain a shared game state** (e.g., scene description, character status, event history).
3.  **Resolve player actions** through the GM, producing a narrated outcome.
4.  **Be runnable** — we must be able to execute your code and observe a multi-turn interaction.

You do not need to implement the full D&D ruleset. A simplified system (e.g., narrative-only resolution, or a basic success/failure mechanic) is acceptable for the base problem.

---

## Logging & Observability

Your system must produce **structured logs** that allow us (and you) to understand what happened during a game session.

### Requirements

1.  **Session Persistence** — Each game session must be saved to persistent storage (file, database, or tracing service). We must be able to run your system, play a game, and then review what happened afterward.

2.  **Replayability** — The logs must contain enough information to reconstruct the sequence of events: what the player said, what the GM reasoned, what outcome was determined, how state changed.

3.  **Accessibility** — Provide a simple way to view logs. This could be:
    - A CLI command (e.g., `python view_logs.py session_001`)
    - A web UI
    - A link to a tracing service (LangSmith, etc.)
    - Just reading a well-structured file

### Implementation Flexibility

We do **not** prescribe a specific format. Choose whatever is most practical for your system:

- **JSONL files** — Simple, portable, easy to parse
- **LangSmith / LangGraph Cloud** — Built-in tracing for LangGraph
- **SQLite or other database** — If you need queryable storage
- **Custom logging service** — If you have a preferred approach

What matters is that we can run your code, play through a session, and then clearly see what happened.

### Why This Matters

Observability is foundational for context engineering. You cannot optimize what you cannot measure. Additionally, **Challenge 4 (The Self-Aware Dungeon)** will require your agent to read its own logs — the logging infrastructure you build here will support that capability.

---

## Guidance

We are deliberately **not** providing a detailed architecture. A simple query to an LLM will give you scaffolding code for a LangGraph multi-agent system. What we are evaluating is:

*   **Your ability to translate a problem description into working code.**
*   **Your architectural choices** — how you structure state, nodes, and edges.
*   **Your preparation for extensibility** — the base problem is just the beginning.

---

## What Comes Next

This document describes only the **base requirement**.

Subsequent documents in this folder will add **context engineering challenges** of increasing complexity. These challenges are designed to break naive implementations and require you to apply techniques from the literature (memory consolidation, cognitive tools, intersubjectivity, self-reflection, etc.).

You should build your base system with the expectation that it will need to evolve.

You *do not* need to solve all the challenges, just get through as many as you feel comfortably demonstrate your capabilities.  A good target is three, but of course you are free to do more.

---

## Submission

Details on submission format and documentation requirements are provided in `99_SUBMISSION.md`.

---

*This is Part 0 of N. Proceed to the next document when you have a working base implementation.*

