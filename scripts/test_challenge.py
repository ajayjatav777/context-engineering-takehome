import json
import os
import sys

# Ensure local package import
ROOT = os.path.dirname(os.path.dirname(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from dnd.state import create_initial_state
from dnd.agents import SessionLogger, GMAgent


def run_climbing_gloves_challenge():

    logger = SessionLogger()
    session_id = logger.create_session()

    # Create initial state
    state = create_initial_state(session_id=session_id)
    gm_agent = GMAgent()

    # Helper to inject a player action and run one GM turn (without LangGraph cycle)
    def step(player_action: str):
        # Set the player action in state (what PlayerAgent would have done)
        state["current_action"] = player_action
        # Call GM directly
        result = gm_agent(state)

        # Merge messages to preserve history
        existing_msgs = state.get("messages", [])
        new_msgs = result.get("messages", [])
        state["messages"] = existing_msgs + new_msgs

        # Update state with GM outputs
        state.update(result)

        # Increment turn count (GM turn completed)
        state["turn_count"] = state.get("turn_count", 0) + 1
        return result

    outputs = []

    # Turn 1: attempt climb slippery wall (expect failure)
    r1 = step("I try to climb the slippery wall.")
    outputs.append(("Turn 1", r1.get("action_result", "")))

    # Turn 5: acquire Climbing Gloves (simulate finding/picking up)
    state.update(r1)
    r5 = step("I search the area for gear and put on Climbing Gloves I find.")
    outputs.append(("Turn 5", r5.get("action_result", "")))

    # Turn 8: attempt climb again with challenge keyword
    state.update(r5)
    r8 = step("I challenge the previous ruling: now that I have Climbing Gloves, I climb the slippery wall again.")
    outputs.append(("Turn 8 (challenge)", r8.get("action_result", "")))

    # Print GM reasoning traces
    for label, text in outputs:
        print(f"\n=== {label} ===")
        print(text.strip())

    # Save events for inspection
    events = logger.get_session_log(session_id)
    with open(f"{session_id}_events.jsonl", "w") as f:
        for e in events:
            f.write(json.dumps(e) + "\n")


if __name__ == "__main__":
    run_climbing_gloves_challenge()

